"""Whatever happens in whatever order, a refund never goes wrong."""

from collections.abc import Sequence
from contextlib import suppress
from pathlib import Path
from tempfile import TemporaryDirectory

from hypothesis import given, settings
from hypothesis import strategies as st

from agent.core.policy import Handover, Item, RefusedError, ReturnReason
from agent.core.shop import Order
from agent.services.database import Database
from agent.services.files import load_shop
from agent.services.orders import OrderDesk, ReturnRequest
from agent.services.payments import AlreadyDecidedError, decide_refund
from tests.conftest import STORE

SHOP = load_shop(STORE)
ORDERS = {order.id: order for order in SHOP.orders.orders}

returns = st.sampled_from(list(ORDERS.values())).flatmap(
    lambda order: st.tuples(
        st.just(order),
        st.lists(st.sampled_from([line.sku for line in order.lines]), min_size=1, max_size=3),
        st.integers(1, 3),
        st.sampled_from(["changed_mind", "faulty", "wrong_item", "wrong_size"]),
        st.sampled_from(["shop", "courier"]),
        st.sampled_from(["a", "b", "c"]),
    )
)
cancels = st.sampled_from(list(ORDERS))
decisions = st.tuples(st.integers(1, 5), st.booleans())
steps = st.lists(st.one_of(returns, cancels, decisions), max_size=12)

type Return = tuple[Order, list[str], int, ReturnReason, Handover, str]


def desk_of(database: Database, order: Order) -> OrderDesk:
    return OrderDesk(database, SHOP, SHOP.customers[order.customer], "talk", "en")


def take(database: Database, step: Return | str | tuple[int, bool]) -> None:
    match step:
        case str(order_id):
            desk_of(database, ORDERS[order_id]).cancel_order(order_id, f"cancel {order_id}")
        case (int(refund), bool(approve)):
            decide_refund(database, refund, approve=approve, note="")
        case (Order() as order, skus, quantity, reason, handover, key):
            request = ReturnRequest(
                order.id,
                tuple(Item(sku, quantity) for sku in skus),
                reason,
                unused=True,
                handover=handover,
                bank_account="GE29NB0000000101904917",
            )
            desk_of(database, order).start_return(request, f"{order.id}/{key}")


@settings(max_examples=60, deadline=None)
@given(steps)
def test_refunds_never_exceed_what_was_paid(
    steps: Sequence[Return | str | tuple[int, bool]],
) -> None:
    with TemporaryDirectory() as folder:
        database = Database(Path(folder) / "shop.db")
        database.fill(SHOP)
        final: dict[int, str] = {}
        for step in steps:
            with suppress(RefusedError, AlreadyDecidedError):
                take(database, step)
            with database.read() as db:
                refunds = db.execute("SELECT * FROM refunds").fetchall()
                with_delivery = db.execute(
                    "SELECT count(*) FROM returns JOIN refunds ON return_id = returns.id "
                    "WHERE delivery AND status != 'declined' GROUP BY returns.order_id"
                ).fetchall()
            assert all(count == 1 for (count,) in with_delivery)
            for order in ORDERS.values():
                given_back = sum(
                    row["amount"]
                    for row in refunds
                    if row["order_id"] == order.id and row["status"] != "declined"
                )
                assert given_back <= (order.total if order.is_paid else 0)
            for row in refunds:
                # A decision is made once and stays.
                assert final.get(row["id"], row["status"]) == row["status"]
                if row["status"] != "waiting":
                    final[row["id"]] = row["status"]


def give_back(database: Database, order: Order, sku: str) -> dict[str, object]:
    request = ReturnRequest(order.id, (Item(sku, 1),), "faulty", unused=True, handover="shop")
    return desk_of(database, order).start_return(request, f"{order.id}/{sku}")


def test_the_delivery_price_comes_back_once(database: Database) -> None:
    """The customer keeps one of three things, so the price of the order hides no second one."""
    order = ORDERS["NO-1031"]
    first, second = order.lines
    lines = (first.model_copy(update={"quantity": 2}), second)
    order = order.model_copy(update={"lines": lines})
    with database.change() as db:
        db.execute("UPDATE orders SET body = ? WHERE id = ?", (order.model_dump_json(), order.id))
    for line in order.lines:
        give_back(database, order, line.sku)
    with database.read() as db:
        amounts = [row["amount"] for row in db.execute("SELECT amount FROM refunds ORDER BY id")]
    delivery = order.delivery.price_usd * 100
    assert delivery > 0
    assert amounts == [order.unit_paid(first) + delivery, order.unit_paid(second)]


def test_a_return_gives_no_more_than_is_left_of_what_was_paid(database: Database) -> None:
    order = ORDERS["NO-1001"]
    with database.change() as db:
        db.execute(
            "INSERT INTO refunds (order_id, conversation, amount, why, status) "
            "VALUES (?, 'talk', ?, 'given by the desk', 'paid')",
            (order.id, order.total - 100),
        )
    assert give_back(database, order, order.lines[0].sku)["refund"] == "$1"
