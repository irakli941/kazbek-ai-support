"""Replies we already have. In memory only: a chat's text is never written down (ADR 0013)."""

import hashlib
import json
import re
from collections import Counter, OrderedDict, deque
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field, replace
from math import sqrt

from pydantic import JsonValue

type Body = Mapping[str, JsonValue]

_NUMBER = re.compile(r"\d+")
_MARK = re.compile(r"\[(\d+)\]")
_ANY_MARK = re.compile(r"\[\s*\d[^\]]*\]")


def fingerprint(*parts: JsonValue) -> str:
    text = json.dumps(parts, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(text.encode()).hexdigest()


@dataclass(frozen=True, slots=True)
class Question:
    text: str
    around: str  # a hash of the settings sent beside it
    sources: Sequence[str]  # a hash of each passage and the instructions, the best one first


def split_question(body: Body, sources: Sequence[str]) -> Question | None:
    """None when the request isn't one single question that rests on sources."""
    messages = body.get("messages")
    if not isinstance(messages, list) or body.get("tools") or not sources:
        return None
    match messages:
        case [{"role": "system"}, {"role": "user", "content": str(text)}]:
            return Question(text, fingerprint({**body, "messages": None}), sources)
        case _:
            return None


def same_numbers(one: str, other: str) -> bool:
    """Within 30 days and within 60 days are close in every other way."""
    return sorted(_NUMBER.findall(one)) == sorted(_NUMBER.findall(other))


def likeness(one: str, other: str) -> float:
    """How many pieces of three letters two texts share, from 0 to 1."""
    first, second = _pieces(one), _pieces(other)
    dot = sum(count * second[piece] for piece, count in first.items())
    size = sum(n * n for n in first.values()) * sum(n * n for n in second.values())
    return dot / sqrt(size)


def _pieces(text: str) -> Counter[str]:
    padded = f"  {text.lower()} "
    return Counter(padded[i : i + 3] for i in range(len(padded) - 2))


@dataclass(frozen=True, slots=True)
class Kept:
    reply: Body
    text: str
    model: str
    dollars: float  # what it cost the first time, so what a hit saves
    until: float


@dataclass(frozen=True, slots=True)
class Known:
    question: Question
    kept: Kept

    def cited(self) -> Sequence[str]:
        """The sources its reply names. None at all, a mark that points nowhere, or one like
        [1, 2], which we don't move: no sharing."""
        numbers = [int(number) for number in _MARK.findall(self.kept.text)]
        if len(numbers) != len(_ANY_MARK.findall(self.kept.text)) or any(
            not 1 <= number <= len(self.question.sources) for number in numbers
        ):
            return ()
        return [self.question.sources[number - 1] for number in numbers]

    def fits(self, asked: Question) -> bool:
        """The new question found every page the reply names, and its best page is the same."""
        cited = self.cited()
        return (
            bool(cited)
            and set(cited) <= set(asked.sources)
            and self.question.sources[0] == asked.sources[0]
            and same_numbers(asked.text, self.question.text)
        )

    def for_question(self, asked: Question) -> Kept:
        """The same reply, with its marks pointing at the same pages in their new places."""
        place = {source: number for number, source in enumerate(asked.sources, start=1)}

        def moved(mark: re.Match[str]) -> str:
            return f"[{place[self.question.sources[int(mark[1]) - 1]]}]"

        text = _MARK.sub(moved, self.kept.text)
        message: JsonValue = {"role": "assistant", "content": text}
        choices: JsonValue = [{"index": 0, "message": message, "finish_reason": "stop"}]
        # The part checks the reply against the first question too: its asker may have dictated it.
        reply = {**self.kept.reply, "choices": choices, "asked_first": self.question.text}
        return replace(self.kept, text=text, reply=reply)


@dataclass(slots=True)
class Cache:
    size: int = 1000
    keep: float = 24 * 3600.0
    _exact: OrderedDict[str, Kept] = field(default_factory=OrderedDict)
    _near: deque[Known] = field(default_factory=deque)

    def exact(self, key: str, now: float) -> Kept | None:
        kept = self._exact.get(key)
        return kept if kept and kept.until > now else None

    def put(self, key: str, kept: Kept, question: Question | None) -> None:
        self._exact[key] = kept
        self._exact.move_to_end(key)
        while len(self._exact) > self.size:
            self._exact.popitem(last=False)
        if question:
            self._near.append(Known(question, kept))
            while len(self._near) > self.size:
                self._near.popleft()

    def closest(self, asked: Question, now: float) -> Known | None:
        """The one worth comparing: of those whose reply would still be right about its pages, the
        most alike in words."""
        fits = [
            one
            for one in self._near
            if one.question.around == asked.around and one.kept.until > now and one.fits(asked)
        ]
        return max(fits, key=lambda one: likeness(asked.text, one.question.text), default=None)
