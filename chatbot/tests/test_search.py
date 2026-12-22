from typing import cast

import numpy as np

from chatbot.core.hits import Places
from chatbot.core.keywords import words
from chatbot.core.passages import Passage
from chatbot.services.search import Index
from chatbot.services.search_models import Embedder, Reranker, Vectors

TEXTS = ["tents and poles", "boots", "tents"]
SHOP = [Passage(text, "en", "Shop", "Gear", text, (text,)) for text in TEXTS]


class Models:
    """Meaning says boots, then poles. The reranker prefers whatever comes last."""

    def passages(self, texts: list[str]) -> Vectors:
        return np.eye(len(texts), dtype=np.float32)

    def question(self, _: str) -> Vectors:
        return np.array([0.5, 0.9, 0.1], dtype=np.float32)

    def scores(self, _: str, texts: list[str]) -> list[float]:
        return [n / 10 for n, _ in enumerate(texts)]


def test_a_hit_remembers_where_each_search_put_it() -> None:
    models = Models()
    index = Index(SHOP, words, cast("Embedder", models))
    both = index.by_both("tents", 2)
    assert {SHOP[i].text: places for i, places in both.items()} == {
        "tents and poles": Places(2, 2),
        "boots": Places(None, 1),
    }
    hits = index.rerank("tents", both, cast("Reranker", models))
    assert [hit.places for hit in hits] == list(both.values())[::-1]
