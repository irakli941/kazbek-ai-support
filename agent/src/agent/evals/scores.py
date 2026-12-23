"""How every measured model did on the held-back cases, as one plain file for the dashboard.

uv run python -m agent.evals.scores

The parts share no code (ADR 0008), so the dashboard reads this file. What counts as solved is
decided here, by the same code as the table in the README.
"""

from statistics import mean

from pydantic import BaseModel

from agent.core.shop import Lang
from agent.evals.cases import HERE, LANGUAGES, Split, load_cases, plays
from agent.evals.replay import REPORTED
from agent.evals.results import PRICES, RESULTS, Line, read
from agent.evals.scoring import judge

SCORES = HERE / "scores.json"
SPLIT: Split = "test"


class Score(BaseModel):
    lang: Lang
    solved: int
    plays: int


class ModelScore(BaseModel):
    model: str
    date: str
    chosen: bool  # it runs the live agent
    langs: list[Score]
    seconds: float  # of the model, for one message
    dollars_per_1000: float  # messages, at list price


class Scores(BaseModel):
    split: Split
    rows: list[ModelScore]


def _score(label: str) -> ModelScore | None:
    """None when the model hasn't played every case exactly once: it isn't comparable."""
    found = {play.id: play for play in plays(load_cases(), SPLIT)}
    lines = {line.outcome.play: line for line in read(label) if line.outcome.play in found}
    if lines.keys() != found.keys() or any(line.run != 1 for line in lines.values()):
        return None
    solved = {name: judge(found[name].case, line.outcome).solved for name, line in lines.items()}
    by_lang = {
        lang: [solved[one] for one in found if found[one].lang == lang] for lang in LANGUAGES
    }
    saved = list(lines.values())
    return ModelScore(
        model=label,
        date=max(line.date for line in saved),
        chosen=label == REPORTED,
        langs=[Score(lang=lang, solved=sum(of), plays=len(of)) for lang, of in by_lang.items()],
        seconds=mean(line.outcome.seconds / max(1, line.outcome.messages) for line in saved),
        dollars_per_1000=_dollars(saved),
    )


def _dollars(lines: list[Line]) -> float:
    read_price, write_price = PRICES[lines[-1].model]
    messages = sum(line.outcome.messages for line in lines)
    into = sum(line.outcome.prompt_tokens for line in lines)
    out = sum(line.outcome.completion_tokens for line in lines)
    return (into * read_price + out * write_price) / messages / 1000


def scores() -> Scores:
    labels = sorted(path.stem for path in RESULTS.glob("*.jsonl"))
    rows = [row for label in labels if (row := _score(label))]
    return Scores(
        split=SPLIT, rows=sorted(rows, key=lambda row: -sum(one.solved for one in row.langs))
    )


def main() -> None:
    SCORES.write_text(scores().model_dump_json(indent=1) + "\n", "utf-8")


if __name__ == "__main__":
    main()
