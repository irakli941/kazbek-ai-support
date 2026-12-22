"""Personal data is swapped for marks before a model or the log sees it, and back for the tools."""

import re
from collections.abc import Callable, Iterable, Mapping

from pydantic import JsonValue

_EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
# Georgian endings are written onto the number, so what follows may be a letter but not a digit.
_ACCOUNT = re.compile(r"\bGE\d{2}\s?[A-Z]{2}(?:\s?\d){16}(?!\d)", re.IGNORECASE)
# Dates, order numbers and product codes come first, so that no number swallows one.
_NUMBER = re.compile(
    r"(?P<plain>\b20\d\d-\d\d-\d\d(?!\d)|\b\d{1,2}[./]\d{1,2}[./]20\d\d(?!\d)"
    r"|\b[Nn][Oo]-\d{4}(?!\d)|\b[A-Z]{3,}-[A-Z]*\d{1,4}(?!\d))"
    r"|(?<!\w)\+?\d(?:[ .()-]{0,2}\d){8,18}(?!\d)"
)
_MARK = re.compile(r"\[(?:name|email|phone|street|bank_account|id_number|card)_\d+\]")
_CARD_DIGITS = range(13, 20)
_ID_DIGITS = 11
_NETWORKS = re.compile(r"4|5[0-8]|6|2[2-7]|3[47]")  # how a card number can start
GONE = "(removed)"


def _is_card(digits: str) -> bool:
    if len(digits) not in _CARD_DIGITS:
        return False
    doubled = [int(d) * 2 if i % 2 else int(d) for i, d in enumerate(reversed(digits))]
    return sum(d - 9 if d > 9 else d for d in doubled) % 10 == 0  # noqa: PLR2004 - the Luhn check


def _has_card(text: str) -> bool:
    """Also when an expiry date or the code from the back is typed right after it."""
    groups = re.findall(r"\d+", text)
    ends = range(1, len(groups) + 1)
    if _is_card("".join(groups)):
        return True
    runs = ("".join(groups[start:end]) for end in ends for start in range(end))
    return any(_NETWORKS.match(run) and _is_card(run) for run in runs)


def without_cards(text: str) -> str:
    """For what is kept of a message: nothing here needs a card number."""
    return _NUMBER.sub(lambda m: GONE if not m["plain"] and _has_card(m[0]) else m[0], text)


def _number_kind(text: str) -> str:
    digits = re.sub(r"\D", "", text)
    if _has_card(text):
        return "card"
    return "id_number" if len(digits) == _ID_DIGITS and not text.startswith("+") else "phone"


class Marks:
    """The marks of one conversation. The same value always gets the same mark."""

    def __init__(
        self, saved: Mapping[str, str] | None = None, known: Iterable[tuple[str, str]] = ()
    ) -> None:
        self.values = dict(saved or {})
        longest_first = sorted(known, key=lambda pair: -len(pair[1]))
        self._known = [(kind, value, _pattern(value)) for kind, value in longest_first]

    def _mark(self, kind: str, value: str) -> str:
        if kind != "card":
            for mark, old in self.values.items():
                if old == value and mark.startswith(f"[{kind}_"):
                    return mark
        number = sum(mark.startswith(f"[{kind}_") for mark in self.values) + 1
        mark = f"[{kind}_{number}]"
        self.values[mark] = GONE if kind == "card" else value
        return mark

    def hide(self, text: str) -> str:
        text = _EMAIL.sub(lambda m: self._mark("email", m[0]), text)
        text = _ACCOUNT.sub(lambda m: self._mark("bank_account", m[0]), text)
        for kind, value, pattern in self._known:
            if pattern.search(text):
                text = pattern.sub(self._mark(kind, value), text)
        return _NUMBER.sub(self._number, text)

    def _number(self, found: re.Match[str]) -> str:
        return found[0] if found["plain"] else self._mark(_number_kind(found[0]), found[0])

    def hide_in(self, value: JsonValue) -> JsonValue:
        return _in_texts(value, self.hide)

    def show_in(self, value: JsonValue) -> JsonValue:
        return _in_texts(value, self.show)

    def show(self, text: str) -> str:
        return _MARK.sub(lambda m: self.values.get(m[0], m[0]), text)


def _pattern(value: str) -> re.Pattern[str]:
    """The value as a word of its own, however it is spaced. Georgian endings may follow."""
    parts = r"[\s,]+".join(re.escape(part) for part in re.split(r"[\s,]+", value))
    return re.compile(rf"(?<!\w){parts}(?![a-z0-9])", re.IGNORECASE)


def _in_texts(value: JsonValue, change: Callable[[str], str]) -> JsonValue:
    match value:
        case str():
            return change(value)
        case list():
            return [_in_texts(part, change) for part in value]
        case dict():
            return {name: _in_texts(part, change) for name, part in value.items()}
        case bool() | float() | None:
            return value
        case int():  # a model may send a phone number without quotes
            text = change(str(value))
            return value if text == str(value) else text
