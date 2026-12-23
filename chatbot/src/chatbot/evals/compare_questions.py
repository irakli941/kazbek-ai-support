"""Compares ways to read Georgian typed in Latin letters, by what the search then finds.

uv run python -m chatbot.evals.compare_questions --model gemini-3.5-flash-lite
"""

import argparse
import re
import sys
from collections.abc import Callable, Sequence
from typing import TYPE_CHECKING

from chatbot.core.hits import Hit
from chatbot.core.latin import MEANS
from chatbot.evals.measure_answers import embedding, patiently
from chatbot.evals.questions import Question, first_right, load_questions, score_search
from chatbot.services.assistant import Search
from chatbot.services.chat_models import ChatModel, ModelError
from chatbot.services.on_this_computer import shop_search
from chatbot.services.settings import Settings
from chatbot.services.shop import latin_reader, load_shop

if TYPE_CHECKING:
    from chatbot.core.passages import Lang

type Found = Sequence[tuple[Question, Sequence[Hit]]]


def by_table(question: str) -> str:
    """The plain way, always the first meaning of the longest match."""
    ways = "|".join(sorted(MEANS, key=len, reverse=True))
    return re.sub(ways, lambda match: MEANS[match[0]][0], question.lower())


def line(name: str, found: Found) -> str:
    places = [first_right([h.passage for h in hits], q) for q, hits in found if q.sections]
    lost = sum(not hits for q, hits in found if q.sections)
    stopped = [not hits for q, hits in found if not q.sections]
    score = score_search(places)
    return (
        f"| {name} | {score.hit_at_1:.2f} | {score.hit_at_5:.2f} | {score.mrr:.2f} "
        f"| {lost} of {len(places)} | {sum(stopped)} of {len(stopped)} |"
    )


def latin_letters(search: Search, questions: Sequence[Question], model: ChatModel) -> None:
    read = latin_reader(load_shop(Settings().store_dir))
    system = (
        "This is Georgian typed in Latin letters. Write it in Georgian letters, changing nothing "
        "else. Leave brand names as they are. Reply with that line only."
    )
    ways: dict[str, tuple[Lang, Callable[[str], str]]] = {
        "nothing (searched as English)": ("en", str),
        "nothing (searched as Georgian)": ("ka", str),
        "a plain letter table": ("ka", by_table),
        "the likeliest spelling": ("ka", read.to_georgian),
        model.name: ("ka", lambda text: patiently(lambda: model.reply(system, text)).text.strip()),
    }
    for name, (lang, change) in ways.items():
        found = [(q, search(change(q.question), lang)) for q in questions if q.group == "latin"]
        print(line(name, found), flush=True)


def main() -> None:
    arguments = argparse.ArgumentParser()
    arguments.add_argument("--model", required=True)
    settings = Settings()
    model = settings.hosted(arguments.parse_args().model)
    questions = [q for q in load_questions() if q.split == "dev"]
    ask = embedding(settings)
    search = shop_search(load_shop(settings.store_dir), settings, lambda text: ask([text])[0])
    print("| Question | hit@1 | hit@5 | MRR | wrongly stopped | rightly stopped |")
    print("|---|---|---|---|---|---|")
    try:
        latin_letters(search, questions, model)
    except ModelError as error:  # nothing is kept: the next start asks all of it again
        print(f"stopped, run it again: {error}")
        sys.exit(75 if error.retry_after else 1)


if __name__ == "__main__":
    main()
