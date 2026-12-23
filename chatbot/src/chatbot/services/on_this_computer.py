"""The assistant people talk to on this computer. It searches as the live chat does."""

from collections.abc import Sequence

from chatbot.core.passages import Passage
from chatbot.services.assistant import Assistant, Search
from chatbot.services.live import Embed, live_search, unpack_vectors
from chatbot.services.pack_live import KEYS_MISSING, LIVE, embed, page_vectors
from chatbot.services.settings import Settings
from chatbot.services.shop import latin_reader, load_shop


def shop_search(shop: Sequence[Passage], settings: Settings, ask: Embed | None = None) -> Search:
    mine = settings.cache_dir / "page-vectors.json"  # another shop's, or a page being edited
    saved = page_vectors(shop, settings, LIVE / "vectors.json", instead=mine)
    vectors = unpack_vectors(saved.packed, saved.count)
    return live_search(shop, vectors, ask or (lambda question: embed([question], settings)[0]))


def shop_assistant(settings: Settings) -> Assistant:
    if not settings.has_cloudflare:
        raise SystemExit(KEYS_MISSING)
    shop = load_shop(settings.store_dir)
    return Assistant(shop_search(shop, settings), settings.answering(), latin_reader(shop))
