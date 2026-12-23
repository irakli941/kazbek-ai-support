"""No comfort of our own: an answer about danger opens with what the page says, not with "No"."""

import re
from typing import Literal

type Asks = Literal["safe", "danger"]

# The endings keep "safety", "climbing safety gear" and "უსაფრთხოება" out.
_ASKS_SAFE = re.compile(r"\bsafe(?:ly)?\b|უსაფრთხო(?!ებ)", re.IGNORECASE)
# The reader of Latin letters may write "სარისქო" for "sarisko".
_ASKS_DANGER = re.compile(
    r"\b(?:danger|risk|hazard|unsafe|deadly)\w*|საშიშ|სახიფათ|სარის[კქ]|რისკი|(?<!უ)საფრთხ",
    re.IGNORECASE,
)

_WRAP = r"[\s*_\"'“”„«»(]*"
_END = (
    rf"{_WRAP}(?:\[\d[^\]]*\]\s*)*(?:[.,;:!—–]+|\s-(?=\s)|$)(?:\s*\[\d[^\]]*\])*[\s.,;:!—–]*{_WRAP}"
)
_LEAD = r"((?:[^.!?,;:—–]{1,60}[,:—–]\s*)?)"
_MOSTLY = (
    r"(?:(?:mostly|generally|usually|largely|probably|უმეტესად|ზოგადად|ძირითადად|ჩვეულებრივ),?\s+)?"
)
_ITS_NOT = (
    r"(?:(?:it|that|they)(?:\s+(?:isn['’]t|aren['’]t|is not|are not)|['’](?:s|re) not)"
    rf"(?:\s+dangerous)?{_END}|(?:საშიში\s+)?არ არის{_END})?"
)
_IT_IS = rf"(?:(?:it|that|they)\s+(?:is|are)(?:\s+safe)?{_END}|უსაფრთხოა{_END})?"
_NO = re.compile(
    rf"{_WRAP}{_LEAD}{_WRAP}{_MOSTLY}(?:no|not really|არა){_END}{_ITS_NOT}", re.IGNORECASE
)
_YES = re.compile(rf"{_WRAP}{_LEAD}{_WRAP}{_MOSTLY}(?:yes|დიახ|კი|ki){_END}{_IT_IS}", re.IGNORECASE)


def asks(question: str) -> Asks | None:
    """Whether a question asks if something is safe, or dangerous. The last such word decides: "I
    heard it is dangerous. Is it safe?" asks about safety."""
    found = [(m.start(), "safe") for m in _ASKS_SAFE.finditer(question)]
    found += [(m.start(), "danger") for m in _ASKS_DANGER.finditer(question)]
    return "safe" if found and max(found)[1] == "safe" else "danger" if found else None


def without_comfort(reply: str, asked: Asks | None) -> str:
    """Cuts a "No" to "is it dangerous?" and a "Yes" to "is it safe?". What follows stays: it is
    what the page says. Only the opening is touched, because a rule that dropped whole sentences
    also dropped warnings ("do not risk crossing late")."""
    opening = {"danger": _NO, "safe": _YES, None: None}[asked]
    found = opening.match(reply) if opening else None
    if not found:
        return reply
    rest = found[1] + reply[found.end() :]
    # Georgian has no capitals.
    return rest[:1].upper() + rest[1:] if rest[:1].isascii() else rest
