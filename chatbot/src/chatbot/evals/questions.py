"""The test set, and the search numbers taken from it. docs/specs/chatbot-evals.md explains them."""

from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from pydantic import BaseModel

from chatbot.core.passages import Lang, Passage

GROUPS = ("en", "ka", "latin")
HERE = Path(__file__).parents[3] / "evals"


class Question(BaseModel):
    id: str
    split: Literal["dev", "test"]
    lang: Lang
    question: str
    sections: list[str]  # empty when the shop's pages don't have the answer
    facts: list[str]  # any one of these in the answer counts as the expected fact

    @property
    def group(self) -> str:
        """en, ka, or latin: Georgian typed in Latin letters. Scores are kept apart by group."""
        return self.id.rsplit(".", 1)[-1]


def read_lines(path: Path) -> list[str]:
    """Not splitlines(), which also cuts at rare characters a model may write inside a line."""
    return path.read_text(encoding="utf-8").split("\n")[:-1] if path.exists() else []


def load_questions() -> list[Question]:
    return [Question.model_validate_json(line) for line in read_lines(HERE / "questions.jsonl")]


@dataclass(frozen=True, slots=True)
class SearchScore:
    hit_at_1: float
    hit_at_5: float
    mrr: float


def first_right(found: Sequence[Passage], question: Question) -> int | None:
    """The place, from 1, of the first passage that has a right section."""
    right = set(question.sections)
    return next((n for n, p in enumerate(found, start=1) if right & set(p.sections)), None)


def score_search(places: Sequence[int | None]) -> SearchScore:
    def hits(depth: int) -> float:
        return sum(place is not None and place <= depth for place in places) / len(places)

    reciprocal = [1 / place for place in places if place is not None and place <= 10]  # noqa: PLR2004 - MRR@10 is the usual depth
    return SearchScore(hits(1), hits(5), sum(reciprocal) / len(places))
