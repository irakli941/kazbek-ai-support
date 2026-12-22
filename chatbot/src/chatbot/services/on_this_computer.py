"""The assistant people talk to on this computer: its search models run here."""

from collections.abc import Sequence

from chatbot.core.hits import Hit
from chatbot.core.keywords import word_pieces
from chatbot.core.passages import Lang, Passage, for_language
from chatbot.services.assistant import Assistant, Search
from chatbot.services.choices import EMBEDDER, RERANKER
from chatbot.services.search import Index
from chatbot.services.search_models import Embedder, Reranker
from chatbot.services.settings import Settings
from chatbot.services.shop import latin_reader, load_shop

CANDIDATES = 10  # passages the reranker reads
PASSAGES = 5  # passages the model reads


def shop_search(shop: Sequence[Passage], settings: Settings) -> Search:
    embedder = Embedder(EMBEDDER, settings.cache_dir)
    reranker = Reranker(RERANKER)
    languages: tuple[Lang, ...] = ("en", "ka")
    indexes = {lang: Index(for_language(shop, lang), word_pieces, embedder) for lang in languages}

    def search(question: str, lang: Lang) -> list[Hit]:
        index = indexes[lang]
        return index.rerank(question, index.by_both(question, CANDIDATES), reranker)[:PASSAGES]

    return search


def shop_assistant(settings: Settings) -> Assistant:
    """The one people talk to: the shop's pages, the winning options, and the models set up."""
    models = settings.answering()
    if not models:
        message = "No model to ask. Set GEMINI_API_KEY, Cloudflare's two settings or GATEWAY_URL."
        raise SystemExit(message)
    shop = load_shop(settings.store_dir)
    return Assistant(shop_search(shop, settings), models, latin_reader(shop))
