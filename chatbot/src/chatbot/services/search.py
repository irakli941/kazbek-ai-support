"""Search over one set of passages in one language: keywords, meaning, both, reranked."""

from collections.abc import Mapping, Sequence

from chatbot.core.hits import Hit, Places
from chatbot.core.keywords import Bm25, Tokenizer
from chatbot.core.passages import Passage
from chatbot.core.ranking import best_first, fuse
from chatbot.services.search_models import Embedder, Reranker


def _place(ranking: Sequence[int], position: int) -> int | None:
    return ranking.index(position) + 1 if position in ranking else None


class Index:
    def __init__(
        self,
        passages: Sequence[Passage],
        tokenizer: Tokenizer,
        embedder: Embedder,
        *,
        with_titles: bool = True,
    ) -> None:
        self.passages = passages
        self._texts = [p.searchable if with_titles else p.text for p in passages]
        self._bm25 = Bm25(self._texts, tokenizer)
        self._embedder = embedder
        self._vectors = embedder.passages(self._texts)

    def by_keywords(self, question: str) -> list[int]:
        return best_first(self._bm25.scores(question))

    def by_meaning(self, question: str) -> list[int]:
        similarity = self._vectors @ self._embedder.question(question)
        return [int(i) for i in (-similarity).argsort(kind="stable")]

    def by_both(self, question: str, depth: int) -> dict[int, Places]:
        """The merged ranking, best first, with the places it was merged from."""
        keywords = self.by_keywords(question)[:depth]
        meaning = self.by_meaning(question)[:depth]
        return {
            position: Places(_place(keywords, position), _place(meaning, position))
            for position in fuse([keywords, meaning])[:depth]
        }

    def rerank(
        self, question: str, candidates: Mapping[int, Places], reranker: Reranker
    ) -> list[Hit]:
        scores = reranker.scores(question, [self._texts[i] for i in candidates])
        hits = [
            Hit(self.passages[position], score, places)
            for (position, places), score in zip(candidates.items(), scores, strict=True)
        ]
        return sorted(hits, key=lambda hit: -hit.score)
