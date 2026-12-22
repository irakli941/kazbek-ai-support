"""What one customer can see and change. Used only by the orders tool server."""

import json
import sqlite3
from collections.abc import Callable
from dataclasses import dataclass, replace

from agent.core import policy
from agent.core.policy import Handover, Item, RefusedError, ReturnReason, refuse
from agent.core.shop import Customer, DiscountKind, Lang, Order, gel
from agent.services.database import Database, write_log
from agent.services.files import ShopFiles


@dataclass(frozen=True, slots=True)
class Plan:
    """What a change will do. `question` is what the customer reads before saying yes."""

    question: str
    refund: int = 0
    delivery: bool = False
    account: str | None = None


@dataclass(frozen=True, slots=True)
class ReturnRequest:
    order_id: str
    items: tuple[Item, ...]
    reason: ReturnReason
    unused: bool
    handover: Handover
    bank_account: str | None = None


@dataclass(frozen=True, slots=True)
class OrderDesk:
    database: Database
    shop: ShopFiles
    customer: Customer
    conversation: str
    lang: Lang

    def _order(self, db: sqlite3.Connection, order_id: str) -> Order:
        row = db.execute(
            "SELECT status, body FROM orders WHERE id = ? AND customer = ?",
            (order_id.strip().upper(), self.customer.id),
        ).fetchone()
        if row is None:
            refuse(f"this customer has no order {order_id}", "tracking#track")
        return Order.model_validate_json(row["body"]).model_copy(update={"status": row["status"]})

    def _orders(self, db: sqlite3.Connection) -> list[Order]:
        ids = db.execute(
            "SELECT id FROM orders WHERE customer = ? ORDER BY id DESC", (self.customer.id,)
        ).fetchall()
        return [self._order(db, row["id"]) for row in ids]

    def _already_back(self, db: sqlite3.Connection, order: Order) -> dict[str, int]:
        back: dict[str, int] = {}
        query = """
            SELECT items FROM returns LEFT JOIN refunds ON return_id = returns.id
            WHERE returns.order_id = ? AND refunds.status IS NOT 'declined'"""
        for row in db.execute(query, (order.id,)):
            for sku, quantity in json.loads(row["items"]).items():
                back[sku] = back.get(sku, 0) + quantity
        return back

    def _name(self, sku: str) -> str:
        return self.shop.products[sku].name.in_(self.lang)

    def _summary(self, order: Order) -> dict[str, object]:
        return {
            "order_id": order.id,
            "status": order.status,
            "placed": str(order.placed),
            "items": [
                {"sku": line.sku, "name": self._name(line.sku), "quantity": line.quantity}
                for line in order.lines
            ],
            "total": gel(order.total, self.lang),
        }

    def list_orders(self) -> list[dict[str, object]]:
        with self.database.read() as db:
            return [self._summary(order) for order in self._orders(db)]

    def get_order(self, order_id: str) -> dict[str, object]:
        with self.database.read() as db:
            order = self._order(db, order_id)
            refunds = db.execute(
                "SELECT amount, status, why FROM refunds WHERE order_id = ? ORDER BY id",
                (order.id,),
            ).fetchall()
            back = self._already_back(db, order)
        return self._summary(order) | {
            "items": [
                {
                    "sku": line.sku,
                    "name": self._name(line.sku),
                    "quantity": line.quantity,
                    "size": line.size,
                    "paid_each": gel(order.unit_paid(line), self.lang),
                    "on_sale": line.sale,
                    "being_returned": back.get(line.sku, 0),
                }
                for line in order.lines
            ],
            "payment": order.payment,
            "is_paid": order.is_paid,
            "discount": order.discount.model_dump() if order.discount else None,
            "delivery": order.delivery.method,
            "delivery_price": gel(order.delivery.price_gel * 100, self.lang),
            "expected": str(order.expected) if order.expected else None,
            "delivered": str(order.delivered) if order.delivered else None,
            "delivery_note": order.note,
            "refunds": [
                {
                    "amount": gel(row["amount"], self.lang),
                    "status": row["status"],
                    "why": row["why"],
                }
                for row in refunds
            ],
        }

    def track_parcel(self, order_id: str) -> dict[str, object]:
        with self.database.read() as db:
            order = self._order(db, order_id)
        return {
            "order_id": order.id,
            "status": order.status,
            "expected": str(order.expected) if order.expected else None,
            "today": str(self.shop.orders.today),
            "events": [f"{event.date}: {event.en}" for event in order.tracking],
        }

    def check_return(self, order_id: str) -> dict[str, object]:
        with self.database.read() as db:
            order = self._order(db, order_id)
            back = self._already_back(db, order)
        items = []
        for line in order.lines:
            left = line.quantity - back.get(line.sku, 0)
            answer = {"sku": line.sku, "name": self._name(line.sku), "can_return": left, "why": ""}
            try:
                policy.return_refund(
                    order,
                    self.customer,
                    [Item(line.sku, max(left, 1))],
                    already=back,
                    categories=self._categories(),
                    today=self.shop.orders.today,
                    reason="changed_mind",
                    unused=True,
                    handover="shop",
                    delivery_given=True,
                )
            except RefusedError as error:
                answer |= {"can_return": 0, "why": str(error)}
            items.append(answer)
        last = policy.last_return_day(order, self.customer)
        return {
            "order_id": order.id,
            "today": str(self.shop.orders.today),
            "last_day": str(last) if last else None,
            "needs_bank_account": order.payment == "cash_on_delivery",
            "items": items,
        }

    def _categories(self) -> dict[str, str]:
        return {product.sku: product.category for product in self.shop.products.values()}

    # Each change has a plan, which only reads and writes the question for the customer. The change
    # plans again inside its own transaction, so two at once can't both pass the rules.

    def plan_return(self, request: ReturnRequest) -> Plan:
        with self.database.read() as db:
            return self._plan_return(db, request)

    def _plan_return(self, db: sqlite3.Connection, request: ReturnRequest) -> Plan:
        order = self._order(db, request.order_id)
        refund = policy.return_refund(
            order,
            self.customer,
            request.items,
            already=self._already_back(db, order),
            categories=self._categories(),
            today=self.shop.orders.today,
            reason=request.reason,
            unused=request.unused,
            handover=request.handover,
            delivery_given=self._delivery_given(db, order),
        )
        account = policy.account_for(order, request.bank_account)
        amount = min(refund.amount, self._refundable(db, order))
        names = "; ".join(f"{self._name(i.sku)} x {i.quantity}" for i in request.items)
        if self.lang == "ka":
            how = "მაღაზიაში მიტანით" if request.handover == "shop" else "კურიერით"
            question = (
                f"დაბრუნება, შეკვეთა {order.id}: {names}; {how}. "
                f"დაგიბრუნდებათ {gel(amount, 'ka')}, როცა ნივთს მივიღებთ და შევამოწმებთ."
            )
            where = f" თანხა ჩაირიცხება ანგარიშზე {account}."
            condition = " ნივთი უხმარი უნდა იყოს, იარლიყითა და შეფუთვით."
        else:
            how = "brought to a shop" if request.handover == "shop" else "picked up by courier"
            question = (
                f"Return from order {order.id}: {names}; {how}. "
                f"You get {gel(amount, self.lang)} back once we have received and checked it."
            )
            where = f" The money goes to the account {account}."
            condition = " It must be unused, with its tags and packaging."
        if account:
            question += where
        if request.reason not in policy.OUR_FAULT:
            question += condition
        return Plan(question, amount, refund.delivery, account)

    def _delivery_given(self, db: sqlite3.Connection, order: Order) -> bool:
        query = """
            SELECT 1 FROM returns JOIN refunds ON return_id = returns.id
            WHERE returns.order_id = ? AND delivery AND status != 'declined'"""
        return db.execute(query, (order.id,)).fetchone() is not None

    def _refundable(self, db: sqlite3.Connection, order: Order) -> int:
        """Whatever the rules say, an order never gives back more than was paid for it."""
        given = db.execute(
            "SELECT coalesce(sum(amount), 0) FROM refunds "
            "WHERE order_id = ? AND status != 'declined'",
            (order.id,),
        ).fetchone()[0]
        return max(order.total - int(given), 0) if order.is_paid else 0

    # A change and its answer are saved together under the call's key. A call that comes again,
    # because its answer was lost, gets that answer and changes nothing.

    def already_done(self, key: str) -> bool:
        with self.database.read() as db:
            return self._done(db, key) is not None

    def _done(self, db: sqlite3.Connection, key: str) -> dict[str, object] | None:
        row = db.execute(
            "SELECT result FROM changes WHERE customer = ? AND key = ?", (self.customer.id, key)
        ).fetchone()
        return json.loads(row["result"]) if row else None

    def _once(
        self, key: str, what: str, change: Callable[[sqlite3.Connection], dict[str, object]]
    ) -> dict[str, object]:
        with self.database.change() as db:
            done = self._done(db, key)
            if done is not None:
                return done
            result = change(db)
            db.execute(
                "INSERT INTO changes VALUES (?, ?, ?)",
                (self.customer.id, key, json.dumps(result, ensure_ascii=False)),
            )
            write_log(db, self.conversation, "tool", what, result)
            return result

    def start_return(self, request: ReturnRequest, key: str) -> dict[str, object]:
        def change(db: sqlite3.Connection) -> dict[str, object]:
            plan = self._plan_return(db, request)
            order_id = self._order(db, request.order_id).id
            items = json.dumps({item.sku: item.quantity for item in request.items})
            return_id = db.execute(
                "INSERT INTO returns (order_id, reason, handover, items, delivery) "
                "VALUES (?, ?, ?, ?, ?)",
                (order_id, request.reason, request.handover, items, plan.delivery),
            ).lastrowid
            why = f"return {return_id}, {request.reason}"
            return {"return_id": return_id} | self._ask_refund(db, order_id, plan, why, return_id)

        return self._once(key, "return started", change)

    def _ask_refund(
        self,
        db: sqlite3.Connection,
        order_id: str,
        plan: Plan,
        why: str,
        return_id: int | None = None,
    ) -> dict[str, object]:
        """Asks the desk for the money. Gives back what the model may say about it."""
        if plan.refund == 0:
            return {"refund": "nothing to pay back"}
        db.execute(
            "INSERT INTO refunds (order_id, return_id, conversation, amount, why, bank_account) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (order_id, return_id, self.conversation, plan.refund, why, plan.account),
        )
        return {
            "refund": gel(plan.refund, self.lang),
            "refund_status": "waits for a person at the support desk, not paid yet",
        }

    def plan_cancel(self, order_id: str) -> Plan:
        with self.database.read() as db:
            return self._plan_cancel(db, order_id)

    def _plan_cancel(self, db: sqlite3.Connection, order_id: str) -> Plan:
        order = self._order(db, order_id)
        policy.check_cancel(order)
        amount = self._refundable(db, order)
        names = "; ".join(f"{self._name(line.sku)} x {line.quantity}" for line in order.lines)
        if self.lang == "ka":
            question = f"შეკვეთის გაუქმება, {order.id}: {names}. "
            question += (
                f"დაგიბრუნდებათ {gel(amount, 'ka')}." if amount else "თანხა ჯერ არ გადაგიხდიათ."
            )
        else:
            question = f"Cancel order {order.id}: {names}. "
            question += (
                f"You get {gel(amount, self.lang)} back."
                if amount
                else "You have not paid for it yet."
            )
        return Plan(question, amount)

    def cancel_order(self, order_id: str, key: str) -> dict[str, object]:
        def change(db: sqlite3.Connection) -> dict[str, object]:
            plan = self._plan_cancel(db, order_id)
            order = self._order(db, order_id)
            db.execute("UPDATE orders SET status = 'cancelled' WHERE id = ?", (order.id,))
            refund = self._ask_refund(db, order.id, plan, "order cancelled")
            return {"order_id": order.id, "status": "cancelled"} | refund

        return self._once(key, "order cancelled", change)

    def plan_discount(self, order_id: str, kind: DiscountKind, code: str | None) -> Plan:
        with self.database.read() as db:
            return self._plan_discount(db, order_id, kind, code)[1]

    def _plan_discount(
        self, db: sqlite3.Connection, order_id: str, kind: DiscountKind, code: str | None
    ) -> tuple[Order, Plan]:
        order = self._order(db, order_id)
        discount = policy.discount_for(
            order,
            self.customer,
            kind,
            self.shop.codes.get((code or "").strip().upper()),
            has_ordered_before=any(
                other.id != order.id and other.status != "cancelled" for other in self._orders(db)
            ),
            today=self.shop.orders.today,
        )
        after = order.model_copy(update={"discount": discount})
        if self.lang == "ka":
            question = (
                f"ფასდაკლება {discount.percent}%, შეკვეთა {order.id}: "
                f"{gel(order.total, 'ka')}-ის ნაცვლად {gel(after.total, 'ka')}."
            )
        else:
            question = (
                f"{discount.percent}% off order {order.id}: "
                f"{gel(after.total, self.lang)} instead of {gel(order.total, self.lang)}."
            )
        return after, Plan(question)

    def apply_discount(
        self, order_id: str, kind: DiscountKind, code: str | None, key: str
    ) -> dict[str, object]:
        def change(db: sqlite3.Connection) -> dict[str, object]:
            after, _ = self._plan_discount(db, order_id, kind, code)
            db.execute(
                "UPDATE orders SET body = ? WHERE id = ?", (after.model_dump_json(), after.id)
            )
            return {"order_id": after.id, "new_total": gel(after.total, self.lang)}

        return self._once(key, "discount applied", change)

    def ask_a_person(self, topic: str, summary: str, key: str) -> dict[str, object]:
        def change(db: sqlite3.Connection) -> dict[str, object]:
            ticket = db.execute(
                "INSERT INTO tickets (conversation, customer, topic, summary) VALUES (?, ?, ?, ?)",
                (self.conversation, self.customer.id, topic, summary),
            ).lastrowid
            answer_time = "a person answers within one working day (contact#hours)"
            return {"ticket": ticket, "answer_time": answer_time}

        return self._once(key, "ticket opened", change)


def clean(request: ReturnRequest) -> ReturnRequest:
    items = tuple(Item(item.sku.strip().upper(), item.quantity) for item in request.items)
    return replace(request, items=items)
