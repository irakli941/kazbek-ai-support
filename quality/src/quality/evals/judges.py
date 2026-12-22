"""Checks each judge against the 40 labels, and prints how far it can be trusted.

uv run python -m quality.evals.judges --ask "@cf/google/gemma-4-26b-a4b-it" gemini-3.8-flash
uv run python -m quality.evals.judges

Every verdict is saved, so a run picks up where it stopped. It ends with 75 when a limit stopped
it, and the `USED` line says what it asked for (ADR 0017). docs/specs/quality-judges.md
"""

import argparse
import asyncio
import itertools
import sys
from collections import defaultdict
from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from pydantic import BaseModel

from quality.core.cache import fingerprint
from quality.core.catalog import MODELS, Tokens
from quality.core.judging import PROMPTS, VerdictError
from quality.core.routes import ROUTES
from quality.core.statistics import Share, kappa, kappa_interval, percentile
from quality.evals.labeled import Labeled, load_labeled
from quality.services.judge import JUDGE, JUDGE_PROMPT, request_for
from quality.services.measured import RESULTS, JudgeRow, JudgeRun, counted, save
from quality.services.models import ModelError, Models
from quality.services.settings import Settings

SAVED = RESULTS / "judgements.jsonl"
AT_ONCE = 4
TRIES = 6
STOPPED = 75  # a limit stopped the run: start it again later
# The labels name an exact version. The page shows a name people know.
_LABELERS = {"claude-fable-5-2 (second model)": "Claude Fable 5.2"}


class Judgement(BaseModel):
    judge: str
    prompt: str
    id: str
    asked: str  # a hash of the request, so a changed prompt or answer is asked again
    backed: bool | None  # None: a reply without a verdict
    seconds: float
    read: int
    wrote: int
    date: str


@dataclass(frozen=True, slots=True)
class Cost:
    dollars: float  # for all the labeled answers
    seconds: float


type Key = tuple[str, str, str]
type Verdicts = Mapping[str, bool | None]


def _key(one: Judgement) -> Key:
    return one.judge, one.prompt, one.id


def load(path: Path = SAVED) -> dict[Key, Judgement]:
    lines = path.read_text("utf-8").splitlines() if path.exists() else []
    return {_key(one): one for one in map(Judgement.model_validate_json, lines)}


def write(saved: Mapping[Key, Judgement], path: Path = SAVED) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = sorted(f"{one.model_dump_json()}\n" for one in saved.values())
    path.write_text("".join(lines), "utf-8")


async def _one(models: Models, judge: str, prompt: str, item: Labeled) -> Judgement:
    body = request_for(item.answer, item.sources, "check", prompt).body()
    for attempt in range(TRIES):
        try:
            reply = await models.ask(judge, body, ROUTES["judge"].patience)
            break
        except ModelError as error:
            if not error.rest or error.whole_allowance or attempt == TRIES - 1:
                raise
            await asyncio.sleep(max(error.rest, 2.0**attempt))
    try:
        backed = PROMPTS[prompt].read(reply.text)
    except VerdictError:
        backed = None
    return Judgement(
        judge=judge,
        prompt=prompt,
        id=item.id,
        asked=fingerprint(body),
        backed=backed,
        seconds=round(reply.seconds, 2),
        read=reply.tokens.read,
        wrote=reply.tokens.wrote,
        date=datetime.now(UTC).date().isoformat(),
    )


async def ask_all(models: Models, judge: str, items: Sequence[Labeled]) -> bool:
    """Whether every answer has its verdict now."""
    saved, turn = load(), asyncio.Semaphore(AT_ONCE)
    stopped = ""
    broke = False
    calls = read = wrote = 0

    async def ask(prompt: str, item: Labeled) -> None:
        nonlocal stopped, broke, calls, read, wrote
        body = request_for(item.answer, item.sources, "check", prompt).body()
        known = saved.get((judge, prompt, item.id))
        if known and known.asked == fingerprint(body):
            return
        async with turn:
            if stopped:
                return
            try:
                one = await _one(models, judge, prompt, item)
            except ModelError as error:
                stopped = str(error)
                broke = not (error.rest or error.whole_allowance)
                return
        calls, read, wrote = calls + 1, read + one.read, wrote + one.wrote
        saved[_key(one)] = one
        write({**load(), _key(one): one})

    await asyncio.gather(*(ask(prompt, item) for prompt in PROMPTS for item in items))
    print(f"{judge}: {stopped or 'asked'}")
    print(f"USED {calls} {read} {wrote}")
    if broke:  # not a limit: starting again would only do the same
        sys.exit(1)
    return not stopped


def row(
    judge: str, prompt: str, verdicts: Verdicts, items: Sequence[Labeled], cost: Cost
) -> JudgeRow:
    def pair(item: Labeled) -> tuple[bool, bool]:
        said = verdicts[item.id]
        # No verdict is no help to anyone, so it counts as a disagreement.
        return (not item.backed if said is None else said), item.backed

    def agreed(pairs: Sequence[tuple[bool, bool]]) -> Share:
        return Share(sum(said == label for said, label in pairs), len(pairs))

    pairs = [pair(item) for item in items]
    clear = [pair(item) for item in items if not item.close_call]
    low, high = kappa_interval(pairs)
    bad = [said for said, label in pairs if not label]
    good = [said for said, label in pairs if label]
    return JudgeRow(
        judge=judge,
        prompt=prompt,
        answers=len(items),
        agreement=counted(agreed(pairs)),
        kappa=kappa(pairs),
        kappa_low=low,
        kappa_high=high,
        missed=counted(Share(sum(bad), len(bad))),
        false_alarms=counted(Share(len(good) - sum(good), len(good))),
        agreement_without_close_calls=counted(agreed(clear)),
        kappa_without_close_calls=kappa(clear),
        dollars_per_1000=cost.dollars / len(items) * 1000,
        seconds=cost.seconds,
        chosen=judge == JUDGE and prompt == JUDGE_PROMPT,
    )


def _both(one: Verdicts, other: Verdicts) -> dict[str, bool | None]:
    """One "no" is enough."""
    return {
        id_: None if one[id_] is None or other[id_] is None else bool(one[id_] and other[id_])
        for id_ in one
    }


def rows(saved: Mapping[Key, Judgement], items: Sequence[Labeled]) -> Iterator[JudgeRow]:
    grouped: dict[tuple[str, str], dict[str, Judgement]] = defaultdict(dict)
    for (judge, prompt, id_), one in saved.items():
        grouped[prompt, judge][id_] = one
    whole = {key: found for key, found in sorted(grouped.items()) if len(found) == len(items)}
    singles = {
        (prompt, judge): (
            {id_: one.backed for id_, one in found.items()},
            Cost(
                sum(MODELS[judge].dollars(Tokens(one.read, one.wrote)) for one in found.values()),
                percentile([one.seconds for one in found.values()], 0.5),
            ),
        )
        for (prompt, judge), found in whole.items()
    }
    for (prompt, judge), (verdicts, cost) in singles.items():
        yield row(MODELS[judge].label, prompt, verdicts, items, cost)
    for (prompt, first_judge), (also, second_judge) in itertools.combinations(singles, 2):
        if prompt == also:
            (first, first_cost), (second, second_cost) = (
                singles[prompt, first_judge],
                singles[prompt, second_judge],
            )
            name = " and ".join(
                MODELS[judge].label for judge in sorted([first_judge, second_judge], reverse=True)
            )
            cost = Cost(
                first_cost.dollars + second_cost.dollars,
                max(first_cost.seconds, second_cost.seconds),
            )
            yield row(name, prompt, _both(first, second), items, cost)


def table(found: Sequence[JudgeRow]) -> Iterator[str]:
    yield (
        "| Judge | Prompt | Agreement | Kappa | Missed | False alarms "
        "| Kappa without the 5 close calls | $ per 1,000 | Seconds |"
    )
    yield "|---|---|---|---|---|---|---|---|---|"
    for one in found:
        clear = one.agreement_without_close_calls
        yield (
            f"| {one.judge}{' (chosen)' if one.chosen else ''} | {one.prompt} "
            f"| {one.agreement.hits}/{one.agreement.of} "
            f"| {one.kappa:.2f} ({one.kappa_low:.2f}-{one.kappa_high:.2f}) "
            f"| {one.missed.hits}/{one.missed.of} | {one.false_alarms.hits}/{one.false_alarms.of} "
            f"| {one.kappa_without_close_calls:.2f} ({clear.hits}/{clear.of}) "
            f"| ${one.dollars_per_1000:.2f} | {one.seconds:.1f} |"
        )


async def _ask(judges: Sequence[str], items: Sequence[Labeled]) -> bool:
    models = Models(Settings())
    return all(await asyncio.gather(*(ask_all(models, judge, items) for judge in judges)))


def main() -> None:
    arguments = argparse.ArgumentParser()
    arguments.add_argument("--ask", nargs="*", default=[], choices=MODELS, metavar="MODEL")
    chosen = arguments.parse_args()
    items = load_labeled()
    whole = not chosen.ask or asyncio.run(_ask(chosen.ask, items))
    saved = load()
    if saved:
        found = sorted(rows(saved, items), key=lambda one: -one.kappa)
        date = max(one.date for one in saved.values())
        save("judges", JudgeRun(date=date, labeler=_LABELERS[items[0].labeler], rows=found))
        print("\n".join(table(found)))
    if not whole:
        sys.exit(STOPPED)


if __name__ == "__main__":
    main()
