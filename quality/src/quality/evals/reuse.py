"""How often the running chatbot answers a question from a reply it kept, and what that saves.

uv run python -m quality.evals.reuse --chatbot http://127.0.0.1:8310 \\
    --model "@cf/google/gemma-4-26b-a4b-it"

Asks both questions of each held-back pair, one after the other, as a visitor would. The chatbot
has to ask through a gateway started with ONLY_MODEL. Every pair is saved, so a run picks up where
it stopped, and it ends with 75 while a pair is missing (ADR 0017).
"""

import argparse
import sys
from collections.abc import Iterator, Mapping, Sequence
from datetime import UTC, datetime
from pathlib import Path

from pydantic import BaseModel

from quality.core.cache import fingerprint
from quality.core.catalog import MODELS
from quality.core.statistics import Share, percentile
from quality.evals.near import PAIRS, Pair
from quality.services.measured import RESULTS
from quality.services.parts import ChatAnswer, NotAnsweredError, Part, ask_chatbot

SAVED = RESULTS / "reuse.jsonl"
STOPPED = 75  # a pair is missing: start the run again later


class Asked(BaseModel):
    """One pair: the first question the model answered, and what came back for the second."""

    id: str
    asked: str  # a hash of both questions
    model: str
    same: bool
    lang: str
    shared: bool  # the second question got the first one's reply
    first_kept: bool = False  # the first came from a kept reply too, so it says nothing of "asked"
    first_seconds: float
    second_seconds: float
    first_dollars: float
    second_dollars: float
    date: str


def load(path: Path = SAVED) -> dict[str, Asked]:
    lines = path.read_text("utf-8").splitlines() if path.exists() else []
    return {one.id: one for one in map(Asked.model_validate_json, lines)}


def _by(model: str, answer: ChatAnswer) -> ChatAnswer:
    """An answer without a model is "I don't know" from the search alone, and that is fine."""
    if answer.model and answer.model.name != model:
        message = f"{answer.model.name} answered, not {model}"
        raise NotAnsweredError(message, limit=True)
    return answer


def ask_pair(part: Part, pair: Pair, model: str) -> Asked:
    first, second = (_by(model, ask_chatbot(part, text)) for text in (pair.one, pair.other))
    return Asked(
        id=pair.id,
        asked=fingerprint([pair.one, pair.other]),
        model=model,
        same=pair.same,
        lang=pair.lang,
        shared=bool(second.model and second.model.kept),
        first_kept=bool(first.model and first.model.kept),
        first_seconds=first.seconds,
        second_seconds=second.seconds,
        first_dollars=(first.model.dollars if first.model else None) or 0,
        second_dollars=(second.model.dollars if second.model else None) or 0,
        date=datetime.now(UTC).date().isoformat(),
    )


def ask_all(part: Part, pairs: Sequence[Pair], model: str, path: Path = SAVED) -> None:
    """Raises NotAnsweredError where it stopped, with every pair before that saved."""
    saved = load(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    for pair in pairs:
        known = saved.get(pair.id)
        if known and (known.asked, known.model) == (fingerprint([pair.one, pair.other]), model):
            continue
        saved[pair.id] = ask_pair(part, pair, model)
        path.write_text("".join(f"{one.model_dump_json()}\n" for one in saved.values()), "utf-8")


def table(saved: Mapping[str, Asked], pairs: Sequence[Pair]) -> Iterator[str]:
    found = [saved[pair.id] for pair in pairs if pair.id in saved]
    if len(found) < len(pairs):
        yield f"NOT FINISHED, don't report: only {len(found)} of {len(pairs)} pairs"
    yield "| Pairs | Language | Shared | Seconds, asked / shared | $ per 1,000, asked / shared |"
    yield "|---|---|---|---|---|"
    for same in (True, False):
        for lang in ("en", "ka"):
            some = [one for one in found if (one.same, one.lang) == (same, lang)]
            shared = [one for one in some if one.shared]
            fresh = [one for one in some if not one.first_kept]
            asked = [one.first_seconds for one in fresh] or [0]
            quick = [one.second_seconds for one in shared] or [0]
            cost = sum(one.first_dollars for one in fresh) / max(1, len(fresh)) * 1000
            saved_cost = sum(one.second_dollars for one in shared) / max(1, len(shared)) * 1000
            yield (
                f"| {'the same question' if same else 'only alike'} | {lang} "
                f"| {Share(len(shared), len(some))} "
                f"| {percentile(asked, 0.5):.1f} / {percentile(quick, 0.5):.1f} "
                f"| ${cost:.3f} / ${saved_cost:.3f} |"
            )


def main() -> None:
    arguments = argparse.ArgumentParser()
    arguments.add_argument("--chatbot", required=True, metavar="ADDRESS")
    arguments.add_argument(
        "--model", required=True, choices=MODELS, help="the gateway's ONLY_MODEL"
    )
    chosen = arguments.parse_args()
    lines = PAIRS.read_text("utf-8").splitlines()
    pairs = [pair for pair in map(Pair.model_validate_json, lines) if pair.split == "test"]
    stopped: NotAnsweredError | None = None
    try:
        ask_all(Part(chosen.chatbot), pairs, MODELS[chosen.model].label)
    except NotAnsweredError as error:
        stopped = error
    print("\n".join(table(load(), pairs)))
    if stopped:
        print(f"stopped, run it again to carry on: {stopped}")
        sys.exit(STOPPED if stopped.limit else 1)


if __name__ == "__main__":
    main()
