"""The 40 chatbot answers a judge is checked against. The labels come from a second model."""

from pydantic import BaseModel

from quality.services.settings import ROOT

LABELED = ROOT / "evals" / "labeled.jsonl"


class Labeled(BaseModel):
    id: str
    lang: str
    answer: str
    sources: list[str]
    backed: bool
    close_call: bool
    labeler: str


def load_labeled() -> list[Labeled]:
    return [Labeled.model_validate_json(line) for line in LABELED.read_text("utf-8").splitlines()]
