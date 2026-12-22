from datetime import date

import pytest

from agent.core.policy import (
    Handover,
    Item,
    RefusedError,
    ReturnReason,
    account_for,
    check_cancel,
    discount_for,
    last_return_day,
    return_refund,
)
from agent.core.shop import DiscountKind
from agent.services.files import ShopFiles

TODAY = date(2026, 12, 21)


def refund(  # noqa: PLR0913 - one argument per fact a customer tells us
    shop: ShopFiles,
    order_id: str,
    *skus: str,
    reason: ReturnReason = "changed_mind",
    unused: bool = True,
    handover: Handover = "shop",
    today: date = TODAY,
    delivery_given: bool = False,
) -> int:
    order = next(order for order in shop.orders.orders if order.id == order_id)
    return return_refund(
        order,
        shop.customers[order.customer],
        [Item(sku, 1) for sku in skus],
        already={},
        categories={p.sku: p.category for p in shop.products.values()},
        today=today,
        reason=reason,
        unused=unused,
        handover=handover,
        delivery_given=delivery_given,
    ).amount


@pytest.mark.parametrize(
    ("order_id", "last"),
    [
        ("NO-1011", date(2026, 12, 21)),  # 30 days, today is the last one
        ("NO-1012", date(2026, 12, 20)),  # ended yesterday
        ("NO-1001", date(2027, 1, 5)),  # Trail Club, 60 days
        ("NO-1041", date(2027, 1, 31)),  # bought for the holidays
        ("NO-1031", date(2027, 2, 12)),  # Trail Club is longer than the holiday rule
        ("NO-1003", None),  # not delivered
    ],
)
def test_last_day_to_return(shop: ShopFiles, order_id: str, last: date | None) -> None:
    order = next(order for order in shop.orders.orders if order.id == order_id)
    assert last_return_day(order, shop.customers[order.customer]) == last


@pytest.mark.parametrize(
    ("facts", "amount"),
    [
        ({"order_id": "NO-1011", "sku": "TENT-MTA2"}, 690_00),
        ({"order_id": "NO-1011", "sku": "TENT-MTA2", "handover": "courier"}, 682_00),
        ({"order_id": "NO-1041", "sku": "JKT-NISLI"}, 531_00),  # paid with 10% off
        ({"order_id": "NO-1051", "sku": "FLT-TSKARO"}, 160_00),  # only a part, delivery stays
        (
            {"order_id": "NO-1051", "sku": "FLT-TSKARO", "reason": "faulty", "handover": "courier"},
            172_00,  # our fault: delivery comes back and the courier is free
        ),
    ],
)
def test_what_comes_back(shop: ShopFiles, facts: dict[str, str], amount: int) -> None:
    sku = facts.pop("sku")
    order_id = facts.pop("order_id")
    assert refund(shop, order_id, sku, **facts) == amount  # type: ignore[arg-type] # plain words here


def test_a_whole_order_back_within_two_weeks_returns_the_delivery_price(shop: ShopFiles) -> None:
    everything = ("CRM-TOROLA", "POL-JOKHIC")
    assert refund(shop, "NO-1031", *everything) == 289_00 + 229_50 + 20_00
    later = date(2026, 12, 29)
    assert refund(shop, "NO-1031", *everything, today=later) == 289_00 + 229_50


def test_the_delivery_price_comes_back_once(shop: ShopFiles) -> None:
    assert refund(shop, "NO-1031", "CRM-TOROLA", reason="faulty") == 289_00 + 20_00
    again = refund(shop, "NO-1031", "POL-JOKHIC", reason="faulty", delivery_given=True)
    assert again == 229_50


@pytest.mark.parametrize(
    ("order_id", "account", "expected"),
    [
        ("NO-1022", "ge29 nb00 0000 0101 9049 17", "GE29NB0000000101904917"),
        ("NO-1022", "GE29NB0000000101904918", "not a Georgian bank account"),  # one digit off
        ("NO-1022", "the usual one", "not a Georgian bank account"),
        ("NO-1022", None, "ask for a bank account"),
        ("NO-1001", "GE29NB0000000101904917", None),  # paid by card, goes back to the card
    ],
)
def test_where_the_money_goes(
    shop: ShopFiles, order_id: str, account: str | None, expected: str | None
) -> None:
    order = next(order for order in shop.orders.orders if order.id == order_id)
    if expected and " " in expected:
        with pytest.raises(RefusedError, match=expected):
            account_for(order, account)
    else:
        assert account_for(order, account) == expected


@pytest.mark.parametrize(
    ("order_id", "sku", "unused", "rule"),
    [
        ("NO-1012", "MAT-BALIAIR", True, "returns#window"),
        ("NO-1003", "LMP-900", True, "returns#window"),
        ("NO-1051", "GAS-230", True, "returns#excluded"),
        ("NO-1011", "TENT-MTA2", False, "returns#condition"),
        ("NO-1011", "BOOT-KLDE", True, "returns#how"),
    ],
)
def test_refusals_name_the_rule(
    shop: ShopFiles, order_id: str, sku: str, rule: str, *, unused: bool
) -> None:
    with pytest.raises(RefusedError, match=rule):
        refund(shop, order_id, sku, unused=unused)


def test_only_orders_not_sent_can_be_cancelled(shop: ShopFiles) -> None:
    for order in shop.orders.orders:
        if order.status in {"awaiting_payment", "placed", "packed"}:
            check_cancel(order)
        else:
            with pytest.raises(RefusedError, match="order-changes#cancel"):
                check_cancel(order)


@pytest.mark.parametrize(
    ("order_id", "kind", "code", "expected"),
    [
        ("NO-1013", "promo_code", "FOG10", 10),
        ("NO-1021", "student", None, 10),
        ("NO-1013", "promo_code", "AUTUMN15", "ended on 2026-11-30"),
        ("NO-1013", "promo_code", "STAFF50", "doesn't exist"),
        ("NO-1013", "promo_code", "NOSUCH", "doesn't exist"),
        ("NO-1013", "promo_code", "WELCOME5", "first order only"),
        ("NO-1013", "student", None, "has not shown a student card"),
        ("NO-1033", "promo_code", "FOG10", "already has a discount"),
        ("NO-1004", "promo_code", "FOG10", "not waiting for payment"),
    ],
)
def test_discounts(
    shop: ShopFiles, order_id: str, kind: DiscountKind, code: str | None, expected: int | str
) -> None:
    order = next(order for order in shop.orders.orders if order.id == order_id)

    def give() -> int:
        return discount_for(
            order,
            shop.customers[order.customer],
            kind,
            shop.codes.get(code or ""),
            has_ordered_before=True,
            today=TODAY,
        ).percent

    if isinstance(expected, int):
        assert give() == expected
    else:
        with pytest.raises(RefusedError, match=expected):
            give()
