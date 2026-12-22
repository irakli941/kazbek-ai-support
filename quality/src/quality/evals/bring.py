"""Brings in what the chatbot measured: the labeled answers, and how each model did.

uv run python -m quality.evals.bring dev

The parts share no code (ADR 0008), so this reads the chatbot's saved files as plain files.
"""

import argparse
from collections import defaultdict
from collections.abc import Iterable
from pathlib import Path

from pydantic import BaseModel

from quality.core.catalog import MODELS, Tokens
from quality.core.statistics import Share, percentile
from quality.evals.labeled import LABELED, Labeled
from quality.services.measured import ModelRow, ModelRun, counted, save
from quality.services.settings import ROOT

CHATBOT = ROOT.parent / "chatbot" / "evals"
# The five the labeler called close, 21 Dec 2026 (docs/decisions.md).
CLOSE_CALLS = {
    "glm-4.7-flash/returns-window.latin",
    "glm-4.7-flash/track-broken-box.latin",
    "glm-4.7-flash/warranty-boots.en",
    "glm-4.7-flash/exchange-other-product.latin",
    "glm-4.7-flash/prod-lamp-water.en",
}


class _Source(BaseModel):
    title: str
    text: str


class _Item(BaseModel):
    id: str
    lang: str
    answer: str
    sources: list[_Source]


class _Label(BaseModel):
    id: str
    backed: bool
    labeler: str


class _Scored(BaseModel):
    model: str
    question: str
    group: str
    right: bool
    seconds: float
    prompt_tokens: int
    completion_tokens: int
    date: str


def _lines(path: Path) -> list[str]:
    return [line for line in path.read_text("utf-8").splitlines() if line]


def labeled_answers(folder: Path = CHATBOT) -> list[Labeled]:
    labels = {
        one.id: one for one in map(_Label.model_validate_json, _lines(folder / "labels.jsonl"))
    }
    return [
        Labeled(
            id=item.id,
            lang=item.lang,
            answer=item.answer,
            sources=[f"{source.title}\n{source.text}" for source in item.sources],
            backed=labels[item.id].backed,
            close_call=item.id in CLOSE_CALLS,
            labeler=labels[item.id].labeler,
        )
        for item in map(_Item.model_validate_json, _lines(folder / "to_label.jsonl"))
    ]


def _row(model: str, group: str, scored: list[_Scored]) -> ModelRow:
    right = Share(sum(one.right for one in scored), len(scored))
    seconds = [one.seconds for one in scored]
    dollars = sum(
        MODELS[model].dollars(Tokens(one.prompt_tokens, one.completion_tokens)) for one in scored
    )
    return ModelRow(
        model=MODELS[model].label,
        lang=group,
        questions=len(scored),
        right=counted(right),
        p50=percentile(seconds, 0.5),
        p95=percentile(seconds, 0.95),
        dollars_per_1000=dollars / len(scored) * 1000,
    )


def _in_catalog(saved_as: str) -> str | None:
    """The chatbot names a file after the last part of a model's name."""
    return next((name for name in MODELS if name.rsplit("/", 1)[-1] == saved_as), None)


def model_run(split: str, folder: Path = CHATBOT) -> ModelRun:
    path = folder / "results" / f"{split}-scores.jsonl"
    by_model: dict[str, list[_Scored]] = defaultdict(list)
    for one in map(_Scored.model_validate_json, _lines(path)):
        if name := _in_catalog(one.model):
            by_model[name].append(one)
    whole = max(map(len, by_model.values()))
    rows = [
        _row(name, group, chosen)
        for name, scored in by_model.items()
        if len(scored) == whole  # a run that stopped halfway isn't comparable
        for group in ("all", "en", "ka", "latin")
        if (chosen := [one for one in scored if group in ("all", one.group)])
    ]
    return ModelRun(date=max(_dates(by_model.values())), split=split, rows=rows)


def _dates(groups: Iterable[list[_Scored]]) -> list[str]:
    return [one.date for scored in groups for one in scored]


def main() -> None:
    arguments = argparse.ArgumentParser()
    arguments.add_argument("split", choices=["dev", "test"])
    chosen = arguments.parse_args()
    LABELED.write_text("".join(f"{one.model_dump_json()}\n" for one in labeled_answers()), "utf-8")
    run = model_run(chosen.split)
    save("models", run)
    for row in run.rows:
        print(
            f"| {row.model} | {row.lang} | {row.right.hits}/{row.right.of} | {row.p50:.1f} "
            f"| {row.p95:.1f} | ${row.dollars_per_1000:.3f} |"
        )


if __name__ == "__main__":
    main()
