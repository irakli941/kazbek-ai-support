"""Stops a change that makes search worse. It runs the live chat's own search, and no model is
asked: the vectors of the pages and of the questions are saved in the repo. So it takes seconds,
needs no key and gives the same result every time.

uv run python -m chatbot.evals.gate             compares with evals/baseline.json
uv run python -m chatbot.evals.gate --save      makes today's numbers the baseline, on purpose
uv run python -m chatbot.evals.gate --vectors   first asks Cloudflare for the vectors not saved yet
"""

import argparse
import json
import sys
from collections.abc import Mapping, Sequence
from datetime import UTC, datetime
from pathlib import Path

from pydantic import BaseModel

from chatbot.evals.live_pages import EmbedAll, live_pages
from chatbot.evals.questions import GROUPS, HERE, first_right, load_questions, score_search
from chatbot.services.chat_models import ModelError
from chatbot.services.live import EMBEDDER, Vector, pack_vectors, unpack_vectors
from chatbot.services.pack_live import embed
from chatbot.services.settings import Settings
from chatbot.services.shop import latin_reader, load_shop

BASELINE = HERE / "baseline.json"
QUESTION_VECTORS = HERE / "question-vectors.json"
MARGIN = 0.03  # less than one question of a group's 24, so a single lost one is seen

type Scores = Mapping[str, Mapping[str, float]]


def worse(baseline: Scores, now: Scores) -> list[str]:
    return [
        f"{group} {name}: {now[group][name]:.3f}, was {before:.3f}"
        for group, scores in baseline.items()
        for name, before in scores.items()
        if now[group][name] < before - MARGIN
    ]


class Kept(BaseModel):
    model: str = EMBEDDER
    vectors: dict[str, str] = {}  # by the text that is searched


def saved_vectors(file: Path, ask: EmbedAll | None) -> EmbedAll:
    """The questions' vectors from the file. A new one is asked for only with `ask`."""

    def vectors(texts: Sequence[str]) -> list[Vector]:
        kept = Kept.model_validate_json(file.read_bytes()) if file.exists() else Kept()
        known = kept.vectors if kept.model == EMBEDDER else {}
        new = [text for text in dict.fromkeys(texts) if text not in known]
        if new and ask is None:
            message = (
                f"{len(new)} questions have no saved vector, the first is {new[0]!r}. A changed "
                "question or a changed reading of Latin letters does that. Run it with --vectors."
            )
            raise ModelError(message)
        if new and ask:
            made = zip(new, ask(new), strict=True)
            known |= {text: pack_vectors([vector]) for text, vector in made}
            used = {text: known[text] for text in dict.fromkeys(texts)}
            file.write_text(Kept(vectors=used).model_dump_json(indent=1) + "\n", "utf-8")
        return [unpack_vectors(known[text], 1)[0] for text in texts]

    return vectors


def measure(ask: EmbedAll | None = None) -> Scores:
    shop = load_shop(Settings().store_dir)
    latin = latin_reader(shop)
    questions = [q for q in load_questions() if q.split == "dev" and q.sections]
    search, _ = live_pages(shop, questions, latin, saved_vectors(QUESTION_VECTORS, ask))
    now: dict[str, dict[str, float]] = {}
    for group in GROUPS:
        places = []
        for question in (q for q in questions if q.group == group):
            found = [hit.passage for hit in search(*latin.read(question.question))]
            places.append(first_right(found, question))
        score = score_search(places)
        now[group] = {
            "hit_at_1": round(score.hit_at_1, 3),
            "hit_at_5": round(score.hit_at_5, 3),
            "mrr": round(score.mrr, 3),
        }
    return now


def main() -> None:
    arguments = argparse.ArgumentParser()
    arguments.add_argument("--save", action="store_true")
    arguments.add_argument("--vectors", action="store_true")
    chosen = arguments.parse_args()
    try:
        now = measure((lambda texts: embed(texts, Settings())) if chosen.vectors else None)
    except ModelError as error:
        sys.exit(str(error))
    if chosen.save:
        # The day is saved with the scores: the README prints it, and git's date comes too late.
        saved = {"saved": datetime.now(UTC).date().isoformat(), "scores": now}
        BASELINE.write_text(json.dumps(saved, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(now, indent=2))
    if lost := worse(json.loads(BASELINE.read_text(encoding="utf-8"))["scores"], now):
        print("Search got worse:", *lost, sep="\n  ")
        print(
            "Fix it. If the drop is wanted, run this again with --save and say why in "
            "docs/decisions.md."
        )
        sys.exit(1)


if __name__ == "__main__":
    main()
