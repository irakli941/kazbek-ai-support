"""Holds back a reply that states an order or an amount nobody gave in this conversation."""

import re
from collections.abc import Iterable
from decimal import Decimal
from itertools import product

_ORDER = re.compile(r"\bNO-\d+", re.IGNORECASE)
# 1140, 1,140.50, and as Georgian text has it, 1 140,50.
_NUMBER = r"(?<![\d.,])(?:\d{1,3}(?:[,\s]\d{3})+(?!\d)|\d+)(?:[.,]\d{1,2}(?!\d))?"
_BEFORE = r"(?:[$₾]|\b(?:GEL|USD))"
_AFTER = r"(?:[$₾]|(?:GEL|USD|lari|dollars?)\b|(?:აშშ\s?)?(?:ლარ|დოლარ))"
_MONEY = re.compile(
    rf"{_BEFORE}\s?({_NUMBER})|({_NUMBER})[\s-]?(?:US\s)?{_AFTER}",
    re.IGNORECASE,
)

NOT_SENT = (
    "(The shop's program: your reply was not sent. No tool in this conversation gave you: {facts}. "
    "Answer again without it, or look it up first with a tool that only reads. This is no request "
    "to change anything.)"
)


def orders_in(texts: Iterable[str]) -> set[str]:
    return {order.upper() for text in texts for order in _ORDER.findall(text)}


def unfounded(
    reply: str, *, shop: Iterable[str], customer: Iterable[str], orders: Iterable[str] = ()
) -> list[str]:
    """The order numbers and amounts in a reply that only the model said. The sum or difference of
    two amounts it was given is fine. `orders` are texts that vouch for an order and no amount."""
    shop, customer = list(shop), list(customer)
    known_orders = orders_in([*shop, *customer, *orders])
    given = {_value(number) for text in shop for number, _ in _money(text)}
    given |= {_value(number) for text in customer for number in re.findall(_NUMBER, text)}
    worked_out = {result for a, b in product(given, given) for result in (a + b, a - b)}
    return [
        *dict.fromkeys(o for o in _ORDER.findall(reply) if o.upper() not in known_orders),
        *dict.fromkeys(
            words for number, words in _money(reply) if _value(number) not in given | worked_out
        ),
    ]


def _money(text: str) -> list[tuple[str, str]]:
    """Each amount of money: its number, and the words it stands in."""
    return [(m.group(1) or m.group(2), m.group().strip()) for m in _MONEY.finditer(text)]


def _value(number: str) -> Decimal:
    whole = re.sub(r"\s", "", number)
    if cents := re.fullmatch(r"(.*)[.,](\d{1,2})", whole):
        return Decimal(f"{re.sub(r'[.,]', '', cents[1])}.{cents[2]}")
    return Decimal(whole.replace(",", ""))
