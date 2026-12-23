"""Brings in what the other parts measured: the labeled answers, and how each model did.

uv run python -m quality.evals.bring

The held-back answers go to the dashboard, as `models.json`. The practice answers, which more
models gave, go beside them as `practice.json`, and word for word as `answers.json`. How the
models did as the order agent is `agent.json`.

The parts share no code (ADR 0008), so this reads the chatbot's saved files as plain files.
"""

from collections import defaultdict
from collections.abc import Iterable, Mapping
from pathlib import Path

from pydantic import BaseModel

from quality.core.catalog import MODELS, Tokens
from quality.core.routes import ROUTES
from quality.core.statistics import Share, percentile
from quality.evals.labeled import LABELED, Labeled
from quality.services.measured import (
    AgentRun,
    Answer,
    AnswerSheet,
    ModelAnswers,
    ModelRow,
    ModelRun,
    Question,
    counted,
    save,
)
from quality.services.settings import ROOT

CHATBOT = ROOT.parent / "chatbot" / "evals"
AGENT = ROOT.parent / "agent" / "evals" / "scores.json"
# The five close calls among the labels, 21 Dec 2026 (docs/decisions.md).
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
    kept_as: str


class _Timed(BaseModel):
    id: str
    seconds: float


class _Asked(BaseModel):
    id: str
    question: str


class _Said(BaseModel):
    id: str
    kind: str
    text: str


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
        one.id: one
        for one in map(_Label.model_validate_json, _lines(folder / "labels.jsonl"))
        if one.kept_as == "reference"  # a label made on the page never replaces one
    }
    return [
        Labeled(
            id=item.id,
            lang=item.lang,
            answer=item.answer,
            sources=[f"{source.title}\n{source.text}" for source in item.sources],
            backed=labels[item.id].backed,
            close_call=item.id in CLOSE_CALLS,
        )
        for item in map(_Item.model_validate_json, _lines(folder / "to_label.jsonl"))
    ]


def _in_turns(folder: Path) -> dict[str, dict[str, float]]:
    """The seconds of the run where the models took turns, by model and question. A run where they
    didn't says as much about the host's hour as about the model (docs/decisions.md)."""
    return {
        path.name.split(",")[0]: {
            one.id: one.seconds for one in map(_Timed.model_validate_json, _lines(path))
        }
        for path in sorted((folder / "results" / "times").glob("*, live search.jsonl"))
    }


def _row(
    model: str, group: str, scored: list[_Scored], in_turns: Mapping[str, float] | None
) -> ModelRow:
    right = Share(sum(one.right for one in scored), len(scored))
    seconds = [
        one.seconds if in_turns is None else in_turns[one.question]
        for one in scored
        if in_turns is None or one.question in in_turns
    ]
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
        chosen=model == ROUTES["chatbot"].demo[0],
    )


def _in_catalog(saved_as: str) -> str | None:
    """The chatbot names a file after the last part of a model's name."""
    return next((name for name in MODELS if name.rsplit("/", 1)[-1] == saved_as), None)


def _by_model(split: str, folder: Path) -> dict[str, list[_Scored]]:
    """A run that stopped halfway isn't comparable, so it is left out."""
    by_model: dict[str, list[_Scored]] = defaultdict(list)
    for one in map(
        _Scored.model_validate_json, _lines(folder / "results" / f"{split}-scores.jsonl")
    ):
        if name := _in_catalog(one.model):
            by_model[name].append(one)
    whole = max(map(len, by_model.values()))
    return {name: scored for name, scored in by_model.items() if len(scored) == whole}


def model_run(split: str, folder: Path = CHATBOT) -> ModelRun:
    by_model = _by_model(split, folder)
    times = _in_turns(folder) if split == "dev" else {}  # stage two took turns itself
    rows = [
        _row(name, group, chosen, times[name.rsplit("/", 1)[-1]] if times else None)
        for name, scored in by_model.items()
        for group in ("all", "en", "ka", "latin")
        if (chosen := [one for one in scored if group in ("all", one.group)])
    ]
    return ModelRun(date=max(_dates(by_model.values())), split=split, rows=rows)


def answer_sheet(folder: Path = CHATBOT) -> AnswerSheet:
    """The practice answers word for word, each with its grade, its time in turns and its price."""
    asked = {
        one.id: one.question
        for one in map(_Asked.model_validate_json, _lines(folder / "questions.jsonl"))
    }
    times = _in_turns(folder)
    by_model = _by_model("dev", folder)
    order = [one.question for one in next(iter(by_model.values()))]
    models = []
    for name, scored in by_model.items():
        short = name.rsplit("/", 1)[-1]
        path = folder / "results" / "dev" / f"{short}, rules, live search.jsonl"
        said = {one.id: one for one in map(_Said.model_validate_json, _lines(path))}
        grades = {one.question: one for one in scored}
        models.append(
            ModelAnswers(
                model=MODELS[name].label,
                answers=[
                    _answer(name, grades[one], said[one], times[short].get(one)) for one in order
                ],
            )
        )
    questions = [Question(id=one, lang=one.rsplit(".", 1)[-1], text=asked[one]) for one in order]
    return AnswerSheet(questions=questions, models=models)


def _answer(model: str, grade: _Scored, said: _Said, seconds: float | None) -> Answer:
    dollars = MODELS[model].dollars(Tokens(grade.prompt_tokens, grade.completion_tokens))
    return Answer(
        right=grade.right,
        seconds=None if seconds is None else round(seconds, 2),
        dollars_per_1000=round(dollars * 1000, 4),
        text="" if said.kind == "failed" else said.text,
    )


def agent_run(path: Path = AGENT) -> AgentRun:
    """The agent's own code decided what is solved (agent.evals.scores)."""
    run = AgentRun.model_validate_json(path.read_text("utf-8"))
    for row in run.rows:
        if name := _in_catalog(row.model):
            row.model = MODELS[name].label
    return run


def _dates(groups: Iterable[list[_Scored]]) -> list[str]:
    return [one.date for scored in groups for one in scored]


def main() -> None:
    LABELED.write_text("".join(f"{one.model_dump_json()}\n" for one in labeled_answers()), "utf-8")
    save("answers", answer_sheet())
    save("agent", agent_run())
    for split, name in (("test", "models"), ("dev", "practice")):
        run = model_run(split)
        save(name, run)
        for row in run.rows:
            print(
                f"| {split} | {row.model} | {row.lang} | {row.right.hits}/{row.right.of} "
                f"| {row.p50:.1f} | {row.p95:.1f} | ${row.dollars_per_1000:.3f} |"
            )


if __name__ == "__main__":
    main()
