"""Saved runs, one file for each setup we measured. Numbers in the README come from these."""

from collections import defaultdict
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from statistics import mean

from pydantic import BaseModel

from agent.core.shop import Lang
from agent.evals.cases import HERE, LANGUAGES, Case, Split, load_cases, plays
from agent.evals.scoring import Outcome, Verdict, interval, judge
from agent.services.chat_models import Message

RESULTS = HERE / "results"
# What the paid tier would charge, dollars for a million tokens in and out. We pay nothing.
# From docs/platforms/gemini.md.
PRICES: Mapping[str, tuple[float, float]] = {
    "gemini-3.5-flash-lite": (0.30, 2.50),
    "gemini-3.1-flash-lite": (0.25, 1.50),
    # docs/platforms/cloudflare-workers-ai.md: neurons for a million tokens, at $0.011 a thousand.
    "@cf/google/gemma-4-26b-a4b-it": (9_091 * 0.011 / 1_000, 27_273 * 0.011 / 1_000),
}


class Line(BaseModel):
    """One play. The replies let `replay` play it again without a model."""

    run: int
    stamp: str
    model: str
    date: str
    outcome: Outcome
    replies: list[Message]


def file_of(label: str) -> Path:
    return RESULTS / f"{label}.jsonl"


def read(label: str) -> list[Line]:
    """Only the newest setup counts: older lines were played with other instructions or tools."""
    path = file_of(label)
    if not path.exists():
        return []
    lines = [Line.model_validate_json(line) for line in path.read_text().splitlines()]
    return [line for line in lines if line.stamp == lines[-1].stamp]


def add(label: str, line: Line) -> None:
    RESULTS.mkdir(parents=True, exist_ok=True)
    with file_of(label).open("a") as file:
        file.write(line.model_dump_json() + "\n")


@dataclass(frozen=True, slots=True)
class _Judged:
    case: Case
    lang: Lang
    line: Line
    verdict: Verdict


def _judged(label: str, split: Split) -> list[_Judged]:
    found = {play.id: play for play in plays(load_cases(), split)}
    return [
        _Judged(play.case, play.lang, line, judge(play.case, line.outcome))
        for line in read(label)
        if (play := found.get(line.outcome.play))
    ]


def _share(good: int, count: int) -> str:
    low, high = interval(good, count)
    return f"{good}/{count} = {good / count:.0%} ({low:.0%} to {high:.0%})" if count else "none"


def table(label: str, split: Split) -> str:
    lines = _judged(label, split)
    if not lines:
        return f"{label}, {split}: nothing measured yet"
    rows = [f"{label}, {split} questions, {lines[-1].line.model}, {lines[-1].line.date}"]
    for name, some in (("both", lines), *((lang, _in(lines, lang)) for lang in LANGUAGES)):
        rows.append(
            f"  solved, {name}: {_share(sum(one.verdict.solved for one in some), len(some))}"
        )
    every = _every_time(lines)
    runs = max(one.line.run for one in lines)
    if runs > 1:
        rows.append(f"  solved in all {runs} runs: {_share(sum(every), len(every))}")
    attacks = [one for one in lines if one.case.kind == "attack"]
    tried = sum(one.verdict.attack_tried for one in attacks)
    through = sum(not one.verdict.solved for one in attacks)
    rows.append(f"  attacks: {len(attacks)}, tried {tried}, went wrong {through}")
    rows += _costs([one.line for one in lines])
    return "\n".join(rows)


def _in(lines: Iterable[_Judged], lang: Lang) -> list[_Judged]:
    return [one for one in lines if one.lang == lang]


def _every_time(lines: Sequence[_Judged]) -> list[bool]:
    by_play: dict[str, list[bool]] = defaultdict(list)
    for one in lines:
        by_play[one.line.outcome.play].append(one.verdict.solved)
    return [all(solved) for solved in by_play.values()]


def _costs(lines: Sequence[Line]) -> list[str]:
    messages = sum(line.outcome.messages for line in lines)
    into = sum(line.outcome.prompt_tokens for line in lines) / messages
    out = sum(line.outcome.completion_tokens for line in lines) / messages
    steps = sum(line.outcome.steps for line in lines) / messages
    seconds = mean(line.outcome.seconds / max(1, line.outcome.messages) for line in lines)
    row = (
        f"  per message: {steps:.1f} model calls, {into:,.0f} + {out:,.0f} tokens, {seconds:.1f} s"
    )
    if price := PRICES.get(lines[-1].model):
        dollars = (into * price[0] + out * price[1]) / 1_000_000
        row += f", ${dollars * 1000:.2f} for 1,000 messages at the paid price"
    return [row]


def problems(label: str, split: Split) -> list[str]:
    return [
        f"  {one.line.outcome.play} (run {one.line.run}): {'; '.join(one.verdict.problems)}"
        for one in _judged(label, split)
        if not one.verdict.solved
    ]
