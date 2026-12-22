"""How to tell that two questions may share one reply. Compares ways, and picks each one's limit.

uv run python -m quality.evals.near

A wrong shared reply costs far more than a missed one saves, so the limit is the lowest at which
no look-alike pair of the practice half gets through. The other half says how well that holds.
"""

import asyncio
import itertools
import sys
from collections.abc import Iterator, Mapping, Sequence
from datetime import UTC, datetime

from pydantic import BaseModel

from quality.core.cache import likeness, same_numbers
from quality.core.catalog import GLM
from quality.core.near import READER, same_question, says_same
from quality.core.statistics import Share
from quality.services.measured import RESULTS
from quality.services.models import ModelError, Models
from quality.services.settings import ROOT, Settings

PAIRS = ROOT / "evals" / "pairs.jsonl"
EMBEDDERS = ("@cf/baai/bge-m3", "@cf/qwen/qwen3-embedding-0.6b")
READERS = (READER, GLM)
_AT_ONCE = 6
_BATCH = 50


class Pair(BaseModel):
    id: str
    split: str
    lang: str
    same: bool
    one: str
    other: str


type Close = Mapping[str, float]  # by the pair's id


def closeness(one: Sequence[float], other: Sequence[float]) -> float:
    dot = sum(a * b for a, b in zip(one, other, strict=True))
    size = (sum(a * a for a in one) * sum(b * b for b in other)) ** 0.5
    return dot / size if size else 0


async def by_meaning(models: Models, name: str, pairs: Sequence[Pair]) -> Close:
    texts = list(dict.fromkeys(text for pair in pairs for text in (pair.one, pair.other)))
    vectors: dict[str, Sequence[float]] = {}
    for start in range(0, len(texts), _BATCH):
        batch = texts[start : start + _BATCH]
        found = await models.vectors(name, batch)
        vectors.update(zip(batch, found, strict=True))
    return {pair.id: closeness(vectors[pair.one], vectors[pair.other]) for pair in pairs}


async def by_reading(models: Models, name: str, pairs: Sequence[Pair]) -> Close:
    """A small model reads both questions and says yes or no: 1 or 0."""
    turn = asyncio.Semaphore(_AT_ONCE)

    async def read(pair: Pair) -> float:
        async with turn:
            for wait in (5, 20, 60):
                try:
                    reply = await models.ask(name, same_question(pair.one, pair.other), 20)
                    return float(says_same(reply.text))
                except ModelError:
                    await asyncio.sleep(wait)
            reply = await models.ask(name, same_question(pair.one, pair.other), 20)
        return float(says_same(reply.text))

    said = await asyncio.gather(*(read(pair) for pair in pairs))
    return {pair.id: close for pair, close in zip(pairs, said, strict=True)}


def through(pairs: Sequence[Pair], close: Close, limit: float) -> Share:
    """How many would share a reply, with the guard on numbers in front."""
    hits = sum(close[pair.id] >= limit and same_numbers(pair.one, pair.other) for pair in pairs)
    return Share(hits, len(pairs))


def lowest_safe(pairs: Sequence[Pair], close: Close) -> float:
    """Rounded up to the next hundredth."""
    worst = max(
        close[pair.id] for pair in pairs if not pair.same and same_numbers(pair.one, pair.other)
    )
    return int(worst * 100 + 1) / 100


def report(
    name: str, pairs: Sequence[Pair], close: Close, limit: float | None = None
) -> Iterator[str]:
    if limit is None:
        limit = lowest_safe([pair for pair in pairs if pair.split == "dev"], close)
    for split, lang in itertools.product(("dev", "test"), ("en", "ka")):
        half = [pair for pair in pairs if pair.split == split and pair.lang == lang]
        same, other = ([p for p in half if p.same is side] for side in (True, False))
        yield (
            f"| {name} | {limit:.2f} | {split} {lang} | {through(same, close, limit)} "
            f"| {through(other, close, limit)} |"
        )
    for pair in pairs:
        if not pair.same and through([pair], close, limit).hits:
            yield f"| {name} | wrongly shared | {pair.id} | {pair.one} | {pair.other} |"


async def _compare(pairs: Sequence[Pair]) -> list[str]:
    models = Models(Settings())
    lines = [
        f"Measured on {datetime.now(UTC).date()}",
        "",
        "| Way | Limit | Half | Same question, shared | Other question, shared |",
        "|---|---|---|---|---|",
        *report("letters", pairs, {pair.id: likeness(pair.one, pair.other) for pair in pairs}),
    ]
    for name in EMBEDDERS:
        lines += report(name, pairs, await by_meaning(models, name, pairs))
    for name in READERS:
        lines += report(name, pairs, await by_reading(models, name, pairs), 1)
    return lines


def main() -> None:
    pairs = [Pair.model_validate_json(line) for line in PAIRS.read_text("utf-8").splitlines()]
    try:
        text = "\n".join(asyncio.run(_compare(pairs)))
    except ModelError as error:
        # Nothing is saved on the way: it is 250 short calls, and a half-made table helps nobody.
        print(f"stopped, run it again: {error}")
        sys.exit(75 if error.rest else 1)
    (RESULTS / "near.md").write_text(text + "\n", "utf-8")
    print(text)


if __name__ == "__main__":
    main()
