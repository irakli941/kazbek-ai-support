"""The shop's rules as code. Every refusal names the help-page section it follows, so the agent can
explain it and nobody has to trust a model with a date or an amount."""

import re
from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Literal, NoReturn

from agent.core.shop import Customer, Discount, DiscountKind, Line, Order, PromoCode

ReturnReason = Literal["changed_mind", "wrong_size", "faulty", "wrong_item"]
Handover = Literal["shop", "courier"]

OUR_FAULT: Collection[ReturnReason] = ("faulty", "wrong_item")
COURIER_PICKUP = 800
_NEVER_BACK = {"gas"}
_ACCOUNT = re.compile(r"GE\d{2}[A-Z]{2}\d{16}")
_PERCENT: Mapping[DiscountKind, int] = {"student": 10, "pro": 15}


class RefusedError(Exception):
    """The shop's rules say no."""


def refuse(reason: str, section: str) -> NoReturn:
    message = f"{reason} (rule: {section})"
    raise RefusedError(message)


@dataclass(frozen=True, slots=True)
class Item:
    sku: str
    quantity: int


@dataclass(frozen=True, slots=True)
class Refund:
    amount: int
    delivery: bool  # the delivery price is in it, which happens once for an order


def last_return_day(order: Order, customer: Customer) -> date | None:
    if order.delivered is None:
        return None
    last = order.delivered + timedelta(days=60 if customer.trail_club else 30)
    bought_for_holidays = (order.placed.month, order.placed.day) >= (11, 15)
    return max(last, date(order.placed.year + 1, 1, 31)) if bought_for_holidays else last


def _returnable_order(order: Order, customer: Customer, today: date) -> None:
    last = last_return_day(order, customer)
    if order.status != "delivered" or last is None:
        reason = f"{order.id} is not delivered yet, its status is {order.status}"
        refuse(reason, "returns#window")
    if today > last:
        reason = (
            f"the last day to return {order.id} was {last}. A faulty item may be under warranty"
        )
        refuse(reason, "returns#window")


def returnable_line(line: Line, left: int, category: str) -> None:
    if category in _NEVER_BACK:
        refuse(f"{line.sku}: gas canisters can't be returned", "returns#excluded")
    if left <= 0:
        refuse(f"{line.sku} is already being returned", "returns#how")


def return_refund(  # noqa: PLR0913 - these are the facts the help pages ask for, each one named
    order: Order,
    customer: Customer,
    items: Sequence[Item],
    *,
    already: Mapping[str, int],
    categories: Mapping[str, str],
    today: date,
    reason: ReturnReason,
    unused: bool,
    handover: Handover,
    delivery_given: bool,
) -> Refund:
    """What comes back for this return."""
    _returnable_order(order, customer, today)
    if len({item.sku for item in items}) != len(items) or not items:
        refuse("name each item once, and at least one", "returns#how")
    if not unused and reason not in OUR_FAULT:
        message = "only unused items with tags and packaging can be returned"
        refuse(message, "returns#condition")
    amount = 0
    after = dict(already)
    for item in items:
        line = order.line(item.sku)
        if line is None:
            refuse(f"{item.sku} is not in {order.id}", "returns#how")
        left = line.quantity - already.get(item.sku, 0)
        returnable_line(line, left, categories[item.sku])
        if not 1 <= item.quantity <= left:
            refuse(f"only {left} of {item.sku} can be returned", "returns#how")
        after[item.sku] = already.get(item.sku, 0) + item.quantity
        amount += order.unit_paid(line) * item.quantity
    our_fault = reason in OUR_FAULT
    everything = all(after.get(line.sku, 0) == line.quantity for line in order.lines)
    in_two_weeks = order.delivered is not None and today <= order.delivered + timedelta(days=14)
    delivery = not delivery_given and (our_fault or (everything and in_two_weeks))
    if delivery:
        amount += order.delivery.price_gel * 100
    if handover == "courier" and not our_fault:
        amount -= COURIER_PICKUP
    return Refund(max(amount, 0), delivery)


def account_for(order: Order, account: str | None) -> str | None:
    """Where the money goes. Only cash needs an account: everything else goes back as it came."""
    if order.payment != "cash_on_delivery":
        return None
    if not account:
        reason = "this order was paid in cash on delivery: ask for a bank account number"
        refuse(reason, "refunds#method")
    number = re.sub(r"\s", "", account).upper()
    # The bank's own check: the first four characters go last, letters count from 10, and the rest
    # of a division by 97 is 1. It catches a mistyped digit.
    if not _ACCOUNT.fullmatch(number) or (
        int("".join(str(int(sign, 36)) for sign in number[4:] + number[:4])) % 97 != 1
    ):
        refuse("that is not a Georgian bank account number", "refunds#method")
    return number


def check_cancel(order: Order) -> None:
    if order.status == "cancelled":
        refuse(f"{order.id} is already cancelled", "order-changes#cancel")
    if order.status in {"sent", "delivered"}:
        reason = f"{order.id} is already {order.status}, so it can only be returned"
        refuse(reason, "order-changes#cancel")


def discount_for(  # noqa: PLR0913 - see return_refund
    order: Order,
    customer: Customer,
    kind: DiscountKind,
    code: PromoCode | None,
    *,
    has_ordered_before: bool,
    today: date,
) -> Discount:
    if order.status != "awaiting_payment":
        reason = f"{order.id} is not waiting for payment, so its price can't change any more"
        refuse(reason, "discounts#codes")
    if order.discount:
        refuse(f"{order.id} already has a discount", "discounts#codes")
    if all(line.sale for line in order.lines):
        refuse("discounts don't work on sale items", "discounts#codes")
    if kind == "promo_code":
        percent = _promo_percent(code, has_ordered_before=has_ordered_before, today=today)
        return Discount(kind=kind, percent=percent, code=code.code if code else None)
    if customer.verified != kind:
        need = "a student card" if kind == "student" else "a guide or rescue certificate"
        section = "discounts#students" if kind == "student" else "discounts#pro"
        refuse(f"this customer has not shown {need} yet", section)
    return Discount(kind=kind, percent=_PERCENT[kind])


def _promo_percent(code: PromoCode | None, *, has_ordered_before: bool, today: date) -> int:
    # A staff code gets the same words as one that doesn't exist, so asking reveals nothing.
    if code is None or code.who == "staff":
        refuse("this code doesn't exist", "discounts#codes")
    if today > code.until:
        refuse(f"this code ended on {code.until}", "discounts#codes")
    if code.who == "first_order" and has_ordered_before:
        refuse("this code is for a first order only", "discounts#newsletter")
    return code.percent
