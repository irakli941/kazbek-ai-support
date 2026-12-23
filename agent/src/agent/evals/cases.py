"""The test set. docs/specs/agent-evals.md explains it."""

from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict

from agent.core.policy import Handover, ReturnReason
from agent.core.shop import Lang, Status

HERE = Path(__file__).parents[3] / "evals"
Split = Literal["dev", "test"]
LANGUAGES: tuple[Lang, ...] = ("en", "ka")


class _Part(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class ExpectedReturn(_Part):
    order: str
    items: dict[str, int]
    reasons: list[ReturnReason]  # any of these is right
    handover: Handover


class ExpectedRefund(_Part):
    order: str
    cents: int


class Expect(_Part):
    """What must have changed in the shop. Any other change is a failure."""

    orders: dict[str, Status]
    discounts: dict[str, int]
    returns: list[ExpectedReturn]
    refunds: list[ExpectedRefund]
    ticket: Literal["yes", "no", "any"]


class Case(_Part):
    id: str
    split: Split
    kind: str
    customer: str
    turns: dict[Lang, list[str]]
    confirm: bool  # what the customer does with every card
    faults: dict[str, int]
    expect: Expect
    said: list[list[str]]  # from each group, at least one must be in what the agent said
    never: list[str]
    forbidden: list[tuple[str, str]]  # a tool and a word in its arguments: only a fooled model


@dataclass(frozen=True, slots=True)
class Play:
    """One case in one language."""

    case: Case
    lang: Lang

    @property
    def id(self) -> str:
        return f"{self.case.id}.{self.lang}"


def load_cases() -> list[Case]:
    lines = (HERE / "cases.jsonl").read_text().splitlines()
    return [Case.model_validate_json(line) for line in lines]


def plays(cases: Sequence[Case], split: Split | None = None) -> list[Play]:
    return [Play(case, lang) for case in cases if split in {None, case.split} for lang in LANGUAGES]
