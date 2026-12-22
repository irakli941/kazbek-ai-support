"""Compares ways to search on the dev questions: uv run python -m chatbot.evals.compare_search"""

import argparse
import functools
import statistics
import time
from collections.abc import Callable, Iterable, Sequence
from itertools import groupby

from chatbot.core.hits import Places
from chatbot.core.keywords import Tokenizer, word_pieces, words
from chatbot.core.passages import Lang, Passage, for_language
from chatbot.evals.questions import GROUPS, Question, first_right, load_questions, score_search
from chatbot.services.choices import EMBEDDERS, RERANKERS
from chatbot.services.on_this_computer import CANDIDATES, PASSAGES
from chatbot.services.search import Index
from chatbot.services.search_models import Embedder, Reranker
from chatbot.services.settings import Settings
from chatbot.services.shop import latin_reader, load_shop

DEPTH = 20

HEADER = (
    "| Search | en hit@1 | en hit@5 | en MRR | ka hit@1 | ka hit@5 | ka MRR "
    "| latin hit@1 | latin hit@5 | latin MRR | time | read |\n"
    "|---|---|---|---|---|---|---|---|---|---|---|---|"
)

type Search = Callable[[Question], Sequence[Passage]]
type Rank = Callable[[Index, str], Sequence[int]]


def whole_pages(passages: Iterable[Passage]) -> list[Passage]:
    """The other way to cut the shop up."""

    def key(passage: Passage) -> tuple[str, str]:
        return passage.lang, passage.id.split("#")[0]

    pages: list[Passage] = []
    for (_, name), group in groupby(passages, key):
        parts = list(group)
        pages.append(
            Passage(
                id=name,
                lang=parts[0].lang,
                page=parts[0].page,
                heading=parts[0].heading if len(parts) == 1 else "",
                text="\n".join(f"{part.heading}\n{part.text}" for part in parts),
                sections=tuple(section for part in parts for section in part.sections),
            )
        )
    return pages


def report(name: str, search: Search, questions: Sequence[Question]) -> None:
    cells = [name]
    seconds: list[float] = []
    lengths: list[int] = []
    for group in GROUPS:
        places = []
        for question in (q for q in questions if q.group == group):
            started = time.perf_counter()
            found = search(question)
            seconds.append(time.perf_counter() - started)
            lengths.append(sum(len(p.text) for p in found[:PASSAGES]))
            places.append(first_right(found, question))
        score = score_search(places)
        cells += [f"{score.hit_at_1:.2f}", f"{score.hit_at_5:.2f}", f"{score.mrr:.2f}"]
    cells += [f"{statistics.median(seconds) * 1000:.0f} ms", f"{statistics.mean(lengths):.0f}"]
    print("| " + " | ".join(cells) + " |", flush=True)


class Bench:
    def __init__(self) -> None:
        self.settings = Settings()
        self.shop = load_shop(self.settings.store_dir)
        latin = latin_reader(self.shop)
        self.questions = [
            q.model_copy(update={"question": latin.read(q.question)[0]})
            for q in load_questions()
            if q.split == "dev" and q.sections
        ]
        self.embedder = functools.cache(self._embedder)

    def _embedder(self, name: str) -> Embedder:
        embedder = Embedder(EMBEDDERS[name], self.settings.cache_dir)
        embedder.question("warm up")
        return embedder

    def indexes(
        self,
        embedder: str,
        *,
        tokenizer: Tokenizer = word_pieces,
        titles: bool = True,
        pages: bool = False,
        all_languages: bool = False,
    ) -> dict[Lang, Index]:
        passages = whole_pages(self.shop) if pages else self.shop
        languages: tuple[Lang, ...] = ("en", "ka")
        return {
            lang: Index(
                passages if all_languages else for_language(passages, lang),
                tokenizer,
                self.embedder(embedder),
                with_titles=titles,
            )
            for lang in languages
        }

    def run(self, name: str, indexes: dict[Lang, Index], rank: Rank) -> None:
        def search(question: Question) -> list[Passage]:
            index = indexes[question.lang]
            return [index.passages[i] for i in rank(index, question.question)[:DEPTH]]

        report(name, search, self.questions)

    def run_reranked(self, name: str, indexes: dict[Lang, Index]) -> None:
        """As the chatbot does it: the reranker reads the first ten of each way to search."""
        reranker = Reranker(RERANKERS[name])
        reranker.scores("warm up", ["warm up"])

        ways: dict[str, Rank] = {
            "keywords": Index.by_keywords,
            "meaning": Index.by_meaning,
            "both": lambda index, question: list(index.by_both(question, CANDIDATES)),
        }
        for way, rank in ways.items():

            def search(question: Question, rank: Rank = rank) -> list[Passage]:
                index = indexes[question.lang]
                candidates = rank(index, question.question)[:CANDIDATES]
                places = dict.fromkeys(candidates, Places())
                hits = index.rerank(question.question, places, reranker)
                return [hit.passage for hit in hits]

            report(f"{way} + {name}", search, self.questions)


def both(index: Index, question: str) -> list[int]:
    return list(index.by_both(question, DEPTH))


def main() -> None:
    arguments = argparse.ArgumentParser()
    arguments.add_argument("--embedders", nargs="*", default=list(EMBEDDERS), choices=EMBEDDERS)
    arguments.add_argument("--rerankers", nargs="*", default=list(RERANKERS), choices=RERANKERS)
    chosen = arguments.parse_args()
    bench = Bench()
    print(HEADER)
    first = chosen.embedders[0]
    whole_words = bench.indexes(first, tokenizer=words)
    bench.run("keywords, whole words", whole_words, Index.by_keywords)
    bench.run("keywords, pieces of words", bench.indexes(first), Index.by_keywords)
    for name in chosen.embedders:
        bench.run(f"meaning, {name}", bench.indexes(name), Index.by_meaning)
        bench.run(f"both, {name}", bench.indexes(name), both)
    print(f"| *Below: {first}*{' |' * 12}")
    bench.run("both, whole words", whole_words, both)
    bench.run("both, no page titles", bench.indexes(first, titles=False), both)
    bench.run("both, whole pages", bench.indexes(first, pages=True), both)
    bench.run("both, all languages at once", bench.indexes(first, all_languages=True), both)
    for name in chosen.rerankers:
        bench.run_reranked(name, bench.indexes(first))


if __name__ == "__main__":
    main()
