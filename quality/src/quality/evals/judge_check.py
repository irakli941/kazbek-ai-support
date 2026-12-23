"""Checks the judge in use on every graded answer of the chatbot's comparison.

uv run python -m quality.evals.judge_check --ask
uv run python -m quality.evals.judge_check

It asks the two models the way the gateway does: the second only when the first said yes. Every
verdict is saved, so a run picks up where it stopped. 110 of the answers were looked at a second
time without the verdict, and that is counted beside the grades. docs/specs/quality-judges.md
"""

import argparse
import asyncio
import sys
from collections.abc import Callable, Iterator, Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal

from pydantic import BaseModel

from quality.core.cache import fingerprint
from quality.core.catalog import MODELS, Tokens
from quality.core.judging import PROMPTS, VerdictError
from quality.core.routes import JUDGES, ROUTES
from quality.core.statistics import Share
from quality.evals.changed import KINDS, Changed, Good, change
from quality.services.judge import JUDGE_PROMPT, request_for
from quality.services.measured import RESULTS, Caught, JudgeCheck, counted, save
from quality.services.models import ModelError, Models
from quality.services.settings import ROOT, Settings

GRADING = ROOT.parent / "chatbot" / "evals" / "grading"
SAVED = RESULTS / "judge-check.jsonl"
SECOND_LOOK = ROOT / "evals" / "judge-check" / "second-look.jsonl"
GRADED = {"dev": ("dev-sheet", "dev-sheet-2"), "test": ("test-sheet",)}
EACH = 10  # changed answers for each kind and language group
AT_ONCE = 6
TRIES = 6
STOPPED = 75


class _Sheet(BaseModel):
    id: str
    group: str
    passages_the_answer_named: tuple[str, ...]
    answer: str


class _Grade(BaseModel):
    id: str
    grade: str
    backed: bool


class Verdict(BaseModel):
    id: str
    asked: str  # a hash of what the judge read, so a changed answer or prompt is asked again
    group: str
    backed: bool  # the grade, or False for a changed answer
    changed: str = ""  # the kind of change, for an answer made wrong on purpose
    said: bool | None  # the pair's verdict. None: a reply without one
    no_from: str = ""  # the model that said no
    dollars: float
    date: str


class Look(BaseModel):
    """What a second look at an answer found, taken without seeing the verdict or the grade."""

    id: str  # its line in sheet.jsonl
    answer: str  # the verdict's id
    look: Literal["backed", "not backed", "can't tell"]  # can't tell: it needs the question
    close_call: bool
    why: str


@dataclass(frozen=True, slots=True)
class Item:
    id: str
    group: str
    backed: bool
    changed: str
    answer: str
    sources: tuple[str, ...]

    @property
    def asked(self) -> str:
        body = request_for(self.answer, self.sources, "check", JUDGE_PROMPT).body()
        return fingerprint([body, *(ROUTES[name].models[0] for name in JUDGES)])


def _lines[T: BaseModel](shape: type[T], path: Path) -> list[T]:
    return [shape.model_validate_json(line) for line in path.read_text("utf-8").splitlines()]


def items(folder: Path = GRADING) -> list[Item]:
    """Every answer that named a source, once: models often wrote the same words. Then the
    changed ones, made from answers that were right and backed."""
    grades = {
        one.id: one for split in GRADED for one in _lines(_Grade, folder / f"{split}-grades.jsonl")
    }
    sheets = [
        one
        for names in GRADED.values()
        for name in names
        for one in _lines(_Sheet, folder / f"{name}.jsonl")
    ]
    once: dict[tuple[str, tuple[str, ...]], _Sheet] = {}
    for one in sorted(sheets, key=lambda sheet: sheet.id):
        if one.passages_the_answer_named:
            once.setdefault((one.answer, one.passages_the_answer_named), one)
    real = [
        Item(
            one.id, one.group, grades[one.id].backed, "", one.answer, one.passages_the_answer_named
        )
        for one in once.values()
    ]
    good = [
        Good(one.id, one.group, one.answer, one.sources)
        for one in real
        if one.backed and grades[one.id].grade == "right"
    ]
    return real + [_as_item(one) for one in change(good, EACH)]


def _as_item(one: Changed) -> Item:
    return Item(
        id=f"{one.of}, {one.kind}",
        group=one.group,
        backed=False,
        changed=one.kind,
        answer=one.answer,
        sources=one.sources,
    )


def load(path: Path = SAVED) -> dict[str, Verdict]:
    return {one.id: one for one in _lines(Verdict, path)} if path.exists() else {}


async def _ask(models: Models, judge: str, item: Item) -> tuple[bool | None, float]:
    body = request_for(item.answer, item.sources, "check", JUDGE_PROMPT).body()
    for attempt in range(TRIES):
        try:
            reply = await models.ask(judge, body, ROUTES["judge"].patience)
            break
        except ModelError as error:
            if error.whole_allowance or attempt == TRIES - 1:
                raise
            await asyncio.sleep(max(error.rest, 2.0**attempt))
    dollars = MODELS[judge].dollars(Tokens(reply.tokens.read, reply.tokens.wrote))
    try:
        return PROMPTS[JUDGE_PROMPT].read(reply.text), dollars
    except VerdictError:
        return None, dollars


async def judge(models: Models, item: Item) -> Verdict:
    said: bool | None = True
    no_from, dollars = "", 0.0
    for name in JUDGES:
        said, cost = await _ask(models, ROUTES[name].models[0], item)
        dollars += cost
        if not said:
            no_from = MODELS[ROUTES[name].models[0]].label
            break
    return Verdict(
        id=item.id,
        asked=item.asked,
        group=item.group,
        backed=item.backed,
        changed=item.changed,
        said=said,
        no_from=no_from,
        dollars=round(dollars, 7),
        date=datetime.now(UTC).date().isoformat(),
    )


def _save(saved: Mapping[str, Verdict], path: Path) -> None:
    # A stop halfway must not cost the verdicts that are already paid for.
    unfinished = path.with_suffix(".new")
    lines = (f"{saved[id_].model_dump_json()}\n" for id_ in sorted(saved))
    unfinished.write_text("".join(lines), "utf-8")
    unfinished.replace(path)


async def ask_all(models: Models, wanted: Sequence[Item], path: Path = SAVED) -> str:
    """Why it stopped, or nothing when every answer has its verdict."""
    saved = {one.id: one for one in known(wanted, load(path))}
    turn = asyncio.Semaphore(AT_ONCE)
    stopped = ""

    async def one(item: Item) -> None:
        nonlocal stopped
        async with turn:
            if stopped:
                return
            try:
                saved[item.id] = await judge(models, item)
            except ModelError as error:
                stopped = str(error)
                return
            _save(saved, path)

    await asyncio.gather(*(one(item) for item in wanted if item.id not in saved))
    return stopped


def known(wanted: Sequence[Item], saved: Mapping[str, Verdict]) -> list[Verdict]:
    """The verdicts that still hold, each beside today's grade: a corrected grade counts at once."""
    return [
        saved[one.id].model_copy(update={"backed": one.backed})
        for one in wanted
        if one.id in saved and saved[one.id].asked == one.asked
    ]


def said_no(some: Sequence[Verdict]) -> Share:
    # A reply without a verdict counts against the judge: a miss, or a false alarm.
    hits = sum(one.said is False or (one.said is None and one.backed) for one in some)
    return Share(hits, len(some))


def summary(found: Sequence[Verdict]) -> JudgeCheck:
    """What the page and the READMEs show."""
    kinds = {kind: said_no([one for one in found if one.changed == kind]) for kind in KINDS}
    return JudgeCheck(
        date=max(one.date for one in found),
        judge=" and ".join(MODELS[ROUTES[name].models[0]].label for name in JUDGES),
        dollars_per_1000=1000 * sum(one.dollars for one in found) / len(found),
        rows=[
            Caught(kind=kind, **counted(share).model_dump())
            for kind, share in sorted(kinds.items(), key=lambda one: -one[1].hits)
        ],
        changed=counted(said_no([one for one in found if one.changed])),
        mistakes=counted(said_no([one for one in found if not one.backed and not one.changed])),
        false_alarms=counted(said_no([one for one in found if one.backed])),
    )


def second_look(found: Sequence[Verdict], looks: Sequence[Look]) -> Iterator[str]:
    """How the grades and the judge fare on the answers that were looked at again."""
    verdicts = {one.id: one for one in found}
    seen = [(verdicts[one.answer], one.look) for one in looks if one.answer in verdicts]
    yield "| First grade | The judge said | Looked at again | Backed | Not backed | Can't tell |"
    yield "|---|---|---|---|---|---|"
    for backed in (False, True):
        for said in (False, True):
            here = [look for one, look in seen if (one.backed, one.said) == (backed, said)]
            counts = [here.count(look) for look in ("backed", "not backed", "can't tell")]
            cells = ["backed" if backed else "not backed", "yes" if said else "no"]
            yield f"| {' | '.join([*cells, str(len(here)), *map(str, counts)])} |"


def table(found: Sequence[Verdict]) -> Iterator[str]:
    def flagged(name: str, some: list[Verdict]) -> str:
        return f"| {name} | {said_no(some)} |"

    yield "| Answers | The judge said no |"
    yield "|---|---|"
    rows: list[tuple[str, Callable[[Verdict], bool]]] = [
        ("Not backed, as graded", lambda one: not one.backed and not one.changed),
        ("One fact changed", lambda one: bool(one.changed)),
        *((f"... {kind}", lambda one, kind=kind: one.changed == kind) for kind in KINDS),
        *(
            (f"... in {group}", lambda one, group=group: bool(one.changed) and one.group == group)
            for group in ("en", "ka", "latin")
        ),
        ("Backed, so a false alarm", lambda one: one.backed),
        *(
            (f"... in {group}", lambda one, group=group: one.backed and one.group == group)
            for group in ("en", "ka", "latin")
        ),
    ]
    for name, chosen in rows:
        yield flagged(name, [one for one in found if chosen(one)])
    silent, dollars = sum(one.said is None for one in found), sum(one.dollars for one in found)
    yield f"{silent} without a verdict. ${dollars:.2f} in all"


def main() -> None:
    arguments = argparse.ArgumentParser()
    arguments.add_argument("--ask", action="store_true")
    chosen = arguments.parse_args()
    wanted = items()
    stopped = asyncio.run(ask_all(Models(Settings()), wanted)) if chosen.ask else ""
    found = known(wanted, load())
    if len(found) < len(wanted):
        print(f"NOT FINISHED, don't report: {len(found)} of {len(wanted)}")
    else:
        save("judge-check", summary(found))
    print("\n".join(table(found)))
    print("\n".join(second_look(found, _lines(Look, SECOND_LOOK))))
    if stopped:
        print(f"stopped, run it again to carry on: {stopped}")
        sys.exit(STOPPED)


if __name__ == "__main__":
    main()
