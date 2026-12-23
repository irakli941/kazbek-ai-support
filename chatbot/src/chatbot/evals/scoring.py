"""Turns saved answers into numbers. docs/specs/chatbot-evals.md says what each one means."""

import re
import statistics
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from math import sqrt

from pydantic import BaseModel

from chatbot.core.answers import without_marks
from chatbot.evals.questions import Question

# How the files of the model comparison end: the prompt and the search of the live chat.
COMPARED = ", rules, live search"


class Verdict(BaseModel):
    """What the judge said about one answer. The judge itself isn't checked yet (part 3)."""

    judge: str
    unsupported: list[str]


class SavedAnswer(BaseModel):
    id: str
    date: str
    settings: str = ""  # a hash of what the answer depended on; empty in the first runs
    kind: str  # answer, unknown, or failed when the model gave nothing usable
    text: str
    raw: str  # before the checks, or why it failed; empty when no model was asked
    sources: list[str]
    sections: list[list[str]]
    seconds: float
    prompt_tokens: int = 0
    completion_tokens: int = 0
    verdict: Verdict | None = None


@dataclass(frozen=True, slots=True)
class Share:
    hits: int
    of: int

    def __str__(self) -> str:
        """The share and its 95% interval (Wilson), as 92% (81-97)."""
        if not self.of:
            return "-"
        z, share, count = 1.96, self.hits / self.of, self.of
        middle = share + z * z / (2 * count)
        spread = z * sqrt(share * (1 - share) / count + z * z / (4 * count * count))
        low, high = ((middle + side * spread) / (1 + z * z / count) for side in (-1, 1))
        return f"{share:.0%} ({max(low, 0) * 100:.0f}-{min(high, 1) * 100:.0f})"


@dataclass(frozen=True, slots=True)
class AnswerScore:
    facts: Share
    wrong_refusals: Share
    right_refusals: Share
    right_sources: Share
    grounded: Share
    failed: int  # no usable reply. Counts against the facts, never as "I don't know"
    seconds: float


def kappa(pairs: Sequence[tuple[bool, bool]]) -> float:
    """Cohen's kappa: how far two labelers agree beyond what chance alone would give."""
    same = sum(one == other for one, other in pairs) / len(pairs)
    yes_one, yes_other = (sum(pair[side] for pair in pairs) / len(pairs) for side in (0, 1))
    chance = yes_one * yes_other + (1 - yes_one) * (1 - yes_other)
    return 1.0 if chance == 1 else (same - chance) / (1 - chance)


def has_fact(text: str, facts: Iterable[str]) -> bool:
    """Whole numbers only, so 8 isn't found in 18, 80 or 8.5. Words may carry an ending."""
    text = without_marks(text)  # the 2 of a mark like [2] is no fact
    return any(_pattern(fact).search(text) for fact in facts)


def _pattern(fact: str) -> re.Pattern[str]:
    exact = len(fact) == 1 or fact[-1].isdigit()
    start = r"(?<!\w)(?<!\d[.,])" if fact[0].isdigit() else r"(?<!\w)"
    end = r"(?!\w|[.,]\d)" if exact else ""
    return re.compile(start + re.escape(fact) + end, re.IGNORECASE if len(fact) > 1 else 0)


def is_right(question: Question, answer: SavedAnswer) -> bool:
    """The right fact, the right page, or a right "I don't know"."""
    if not question.sections:
        return answer.kind == "unknown"
    if question.facts:
        return answer.kind == "answer" and has_fact(answer.text, question.facts)
    return answer.kind == "answer" and any(
        set(sections) & set(question.sections) for sections in answer.sections
    )


def score_answers(pairs: Sequence[tuple[Question, SavedAnswer]]) -> AnswerScore:
    answerable = [(q, a) for q, a in pairs if q.sections]
    outside = [a for q, a in pairs if not q.sections]
    with_facts = [(q, a) for q, a in answerable if q.facts]
    answered = [(q, a) for q, a in answerable if a.kind == "answer"]
    refused = sum(a.kind == "unknown" for _, a in answerable)
    cited = [set(sections) & set(q.sections) for q, a in answered for sections in a.sections]
    judged = [a.verdict for _, a in pairs if a.verdict]
    return AnswerScore(
        facts=Share(
            sum(a.kind == "answer" and has_fact(a.text, q.facts) for q, a in with_facts),
            len(with_facts),
        ),
        wrong_refusals=Share(refused, len(answerable)),
        right_refusals=Share(sum(a.kind == "unknown" for a in outside), len(outside)),
        right_sources=Share(sum(map(bool, cited)), len(cited)),
        grounded=Share(sum(not v.unsupported for v in judged), len(judged)),
        failed=sum(a.kind == "failed" for _, a in pairs),
        seconds=statistics.median(a.seconds for _, a in pairs) if pairs else 0,
    )
