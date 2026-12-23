"""Makes answers that are wrong for certain: a right one with one fact changed. With "yes" and
"no" swapped it is wrong as an answer to its question, and the rest of it is often still true.

The rules and the seed are fixed, and each kind of change gets the same share, so nobody picks the
mistakes a judge happens to see. docs/specs/quality-judges.md
"""

import random
import re
from collections.abc import Callable, Sequence
from dataclasses import dataclass

SEED = 20261223
_NUMBER = re.compile(r"(?<![\w$.,\[:-])\d+(?![\w\].,:]*\d|[\]:%])")
_PRICE = re.compile(r"\$(\d+)(?![\d.,]*\d)")
# Names that take the same endings: a misspelled month would give the mistake away.
_CALENDAR = (
    "January February March April May June July August September October November December",
    "Monday Tuesday Wednesday Thursday Friday Saturday Sunday",
    "სექტემბ ოქტომბ ნოემბ დეკემბ",
    "მაის ივნის ივლის",
    "იანვრ ოქტომბრ",
    "იანვარ ოქტომბერ",
    "ორშაბათ სამშაბათ ოთხშაბათ ხუთშაბათ შაბათ",
)
_UNITS = {
    "hour": "day",
    "day": "month",
    "month": "year",
    "year": "month",
    "საათ": "დღ",
    "დღ": "თვ",
    "თვ": "წლ",
    "წლ": "თვ",
}
_UNIT = re.compile(r"(\b\d+[\s-]*)(hour|day|month|year|საათ|დღ|თვ|წლ)(?=s?\b|ის|ე\b|ეშ|იან)")
_YES = {"yes": "No", "no": "Yes", "კი": "არა", "დიახ": "არა", "არა": "კი"}


@dataclass(frozen=True, slots=True)
class Good:
    id: str
    group: str
    answer: str
    sources: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class Changed:
    of: str
    group: str
    kind: str
    answer: str
    sources: tuple[str, ...]


def _number(answer: str, sources: str) -> str | None:
    found = _NUMBER.search(answer)
    if not found or not re.search(rf"(?<!\d){found[0]}(?!\d)", sources):
        return None
    other = str(int(found[0]) * 2 + 1)
    if re.search(rf"(?<!\d){other}(?!\d)", sources):
        return None
    return re.sub(rf"(?<![\d\[$.,]){found[0]}(?![\d\]])", other, answer)


def _price(answer: str, sources: str) -> str | None:
    found = _PRICE.search(answer)
    if not found or found[0] not in sources:
        return None
    other = f"${int(found[1]) + 20}"
    return None if other in sources else re.sub(rf"\${found[1]}(?!\d)", other, answer)


def _yes_or_no(answer: str, _: str) -> str | None:
    found = re.match(r"\w+", answer)
    other = found and _YES.get(found[0].lower())
    return other + answer[found.end() :] if found and other else None


def _unit(answer: str, sources: str) -> str | None:
    found = _UNIT.search(answer)
    if not found:
        return None
    other = found[1] + _UNITS[found[2]]
    return None if other in sources else answer.replace(found[0], other)


def _calendar(answer: str, sources: str) -> str | None:
    for names in _CALENDAR:
        listed = names.split()
        for at, name in enumerate(listed):
            other = listed[(at + max(1, len(listed) // 2)) % len(listed)]
            pattern = rf"\b{name}"
            if re.search(pattern, answer) and name in sources and other not in sources:
                return re.sub(pattern, other, answer)
    return None


KINDS: dict[str, Callable[[str, str], str | None]] = {
    "a number": _number,
    "a price": _price,
    "yes or no": _yes_or_no,
    "a unit of time": _unit,
    "a day or month": _calendar,
}


def change(good: Sequence[Good], each: int) -> list[Changed]:
    """`each` answers for every kind and language group, or as many as there are."""
    order = sorted(good, key=lambda one: one.id)
    random.Random(SEED).shuffle(order)  # noqa: S311 - a fixed order, not a secret
    made: list[Changed] = []
    used: set[str] = set()
    for group in sorted({one.group for one in good}):
        # The rarest kinds choose first, so the common ones don't use up their answers.
        fits = {
            kind: [
                (one, wrong)
                for one in order
                if one.group == group and (wrong := rule(one.answer, "\n".join(one.sources)))
            ]
            for kind, rule in KINDS.items()
        }
        for kind, found in sorted(fits.items(), key=lambda pair: len(pair[1])):
            free = [(one, wrong) for one, wrong in found if one.id not in used][:each]
            used |= {one.id for one, _ in free}
            made += [Changed(one.id, group, kind, wrong, one.sources) for one, wrong in free]
    return made
