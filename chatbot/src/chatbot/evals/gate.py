"""Stops a change that makes search worse. No language model is asked, so it is free and the same
every time.

uv run python -m chatbot.evals.gate          compares with evals/baseline.json
uv run python -m chatbot.evals.gate --save   makes today's numbers the baseline, on purpose
"""

import argparse
import json
import sys
from collections.abc import Mapping
from datetime import UTC, datetime

from chatbot.evals.questions import GROUPS, HERE, first_right, load_questions, score_search
from chatbot.services.on_this_computer import shop_search
from chatbot.services.settings import Settings
from chatbot.services.shop import latin_reader, load_shop

BASELINE = HERE / "baseline.json"
MARGIN = 0.03  # less than one question of a group's 24, so a single lost one is seen

type Scores = Mapping[str, Mapping[str, float]]


def worse(baseline: Scores, now: Scores) -> list[str]:
    return [
        f"{group} {name}: {now[group][name]:.3f}, was {before:.3f}"
        for group, scores in baseline.items()
        for name, before in scores.items()
        if now[group][name] < before - MARGIN
    ]


def measure() -> Scores:
    settings = Settings()
    shop = load_shop(settings.store_dir)
    search, latin = shop_search(shop, settings), latin_reader(shop)
    questions = [q for q in load_questions() if q.split == "dev" and q.sections]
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
    save = arguments.parse_args().save
    now = measure()
    if save:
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
