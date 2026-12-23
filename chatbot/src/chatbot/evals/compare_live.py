"""Compares ways to search on the live chat's host, on the dev questions, with its hosted model:
uv run python -m chatbot.evals.compare_live. `--ask` shows the places for one question instead."""

import argparse
from collections.abc import Sequence
from operator import mul

from chatbot.core.keywords import Bm25, word_pieces
from chatbot.core.passages import Lang, Passage, for_language
from chatbot.core.ranking import best_first, fuse
from chatbot.evals.questions import GROUPS, first_right, load_questions, score_search
from chatbot.services.live import Vector, fingerprint, unpack_vectors
from chatbot.services.pack_live import LIVE, Vectors, embed
from chatbot.services.settings import Settings
from chatbot.services.shop import latin_reader, load_shop

DEPTHS = (5, 6, 7, 8, 10)
CANDIDATES = (10, 20, 40)


class Pages:
    def __init__(self, shop: Sequence[Passage], vectors: Sequence[Vector], lang: Lang) -> None:
        self.pages = for_language(shop, lang)
        of = {(p.id, p.lang): vector for p, vector in zip(shop, vectors, strict=True)}
        self.vectors = [of[p.id, p.lang] for p in self.pages]
        self.keywords = Bm25([p.searchable for p in self.pages], word_pieces)

    def ranked(self, question: str, asked: Vector, candidates: int) -> list[Passage]:
        words = best_first(self.keywords.scores(question))[:candidates]
        meaning = best_first([sum(map(mul, asked, vector)) for vector in self.vectors])
        return [self.pages[i] for i in fuse([words, meaning[:candidates]])]


def main() -> None:
    arguments = argparse.ArgumentParser()
    arguments.add_argument("--ask")
    chosen = arguments.parse_args()
    settings = Settings()
    shop = load_shop(settings.store_dir)
    saved = Vectors.model_validate_json((LIVE / "vectors.json").read_bytes())
    if saved.fingerprint != fingerprint(shop):
        message = "the pages changed: run chatbot.services.pack_live first"
        raise SystemExit(message)
    vectors = unpack_vectors(saved.packed, saved.count)
    sides: dict[Lang, Pages] = {"en": Pages(shop, vectors, "en"), "ka": Pages(shop, vectors, "ka")}
    latin = latin_reader(shop)

    if chosen.ask:
        searched, lang = latin.read(chosen.ask)
        asked = embed([searched], settings)[0]
        for candidates in CANDIDATES:
            found = sides[lang].ranked(searched, asked, candidates)[: max(DEPTHS)]
            print(candidates, [passage.id for passage in found])
        return

    questions = [q for q in load_questions() if q.split == "dev" and q.sections]
    searched_as = [latin.read(q.question)[0] for q in questions]
    asked_as = embed(searched_as, settings)
    print("| Candidates | Group | hit@1 | MRR | " + " | ".join(f"hit@{d}" for d in DEPTHS) + " |")
    for candidates in CANDIDATES:
        for group in GROUPS:
            places = [
                first_right(sides[q.lang].ranked(text, asked, candidates), q)
                for q, text, asked in zip(questions, searched_as, asked_as, strict=True)
                if q.group == group
            ]
            score = score_search(places)
            hits = [sum(p is not None and p <= d for p in places) / len(places) for d in DEPTHS]
            cells = [f"{score.hit_at_1:.3f}", f"{score.mrr:.3f}", *(f"{hit:.3f}" for hit in hits)]
            print(f"| {candidates} | {group} | " + " | ".join(cells) + " |")


if __name__ == "__main__":
    main()
