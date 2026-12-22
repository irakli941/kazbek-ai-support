"""Compares what is done to a question before "I don't know": Latin letters and a second search.

uv run python -m chatbot.evals.compare_questions --model gemini-3.5-flash-lite
"""

import argparse
import re
import sys
from collections.abc import Callable, Sequence

from chatbot.core.answers import rewrite_question
from chatbot.core.hits import Hit
from chatbot.core.latin import MEANS
from chatbot.core.passages import Lang
from chatbot.evals.measure_answers import patiently
from chatbot.evals.questions import GROUPS, Question, first_right, load_questions, score_search
from chatbot.services.assistant import REFUSE_BELOW, Search
from chatbot.services.chat_models import ChatModel, ModelError
from chatbot.services.on_this_computer import shop_search
from chatbot.services.settings import Settings
from chatbot.services.shop import latin_reader, load_shop

LIMITS = (0.0, 0.003, 0.05, 0.1, 0.3)

type Found = Sequence[tuple[Question, Sequence[Hit]]]


def by_table(question: str) -> str:
    """The plain way, always the first meaning of the longest match."""
    ways = "|".join(sorted(MEANS, key=len, reverse=True))
    return re.sub(ways, lambda match: MEANS[match[0]][0], question.lower())


def line(name: str, found: Found) -> str:
    places = [first_right([h.passage for h in hits], q) for q, hits in found if q.sections]
    lost = sum(hits[0].score < REFUSE_BELOW for q, hits in found if q.sections)
    stopped = [hits[0].score < REFUSE_BELOW for q, hits in found if not q.sections]
    score = score_search(places)
    return (
        f"| {name} | {score.hit_at_1:.2f} | {score.hit_at_5:.2f} | {score.mrr:.2f} "
        f"| {lost} of {len(places)} | {sum(stopped)} of {len(stopped)} |"
    )


def rewritten(model: ChatModel, question: str, lang: Lang) -> str:
    prompt = rewrite_question(question, lang)
    return patiently(lambda: model.reply(prompt.system, prompt.question)).text.strip()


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


def second_search(search: Search, questions: Sequence[Question], model: ChatModel) -> None:
    read = latin_reader(load_shop(Settings().store_dir))
    tried: list[tuple[Question, Sequence[Hit], Sequence[Hit]]] = []
    for question in questions:
        asked, lang = read.read(question.question)
        first = search(asked, lang)
        second: Sequence[Hit] = first
        if first[0].score < max(LIMITS):
            again = rewritten(model, asked, lang)
            second = search(again, lang)
            print(f"{question.id}: {first[0].score:.3f} to {second[0].score:.3f}, {again}")
        tried.append((question, first, second))
    for limit in LIMITS:
        for group in GROUPS:
            found = [
                (q, max(first, second, key=lambda hits: hits[0].score))
                if first[0].score < limit
                else (q, first)
                for q, first, second in tried
                if q.group == group
            ]
            print(line(f"again under {limit}, {group}", found))
        print(f"  second searches: {sum(first[0].score < limit for _, first, _ in tried)}")


def main() -> None:
    arguments = argparse.ArgumentParser()
    arguments.add_argument("--model", required=True)
    settings = Settings()
    model = settings.hosted(arguments.parse_args().model)
    questions = [q for q in load_questions() if q.split == "dev"]
    search = shop_search(load_shop(settings.store_dir), settings)
    print("| Question | hit@1 | hit@5 | MRR | wrongly stopped | rightly stopped |")
    print("|---|---|---|---|---|---|")
    try:
        latin_letters(search, questions, model)
        second_search(search, questions, model)
    except ModelError as error:  # nothing is kept: the next start asks all of it again
        print(f"stopped, run it again: {error}")
        sys.exit(75 if error.retry_after else 1)


if __name__ == "__main__":
    main()
