"""Search over the shop's pages and products for the research sub-agent. SQLite's own full-text
index, by pieces of three letters: Georgian endings change, so whole words would miss."""

import re
import sqlite3
from pathlib import Path

from agent.core.shop import Lang
from agent.services.files import load_reviews, load_shop

_SECTION = re.compile(
    r"^## (?P<title>.+?) \{#(?P<id>[\w-]+)\}\n(?P<text>.*?)(?=^## |\Z)", re.MULTILINE | re.DOTALL
)
_WORD = re.compile(r"\w{3,}")
_LANGUAGES: tuple[Lang, ...] = ("en", "ka")
_BEST = 5


class Library:
    def __init__(self, store: Path) -> None:
        self._reviews = load_reviews(store)
        self._db = sqlite3.connect(":memory:", check_same_thread=False)
        self._db.execute(
            "CREATE VIRTUAL TABLE page USING fts5(id UNINDEXED, lang UNINDEXED, title, text, "
            "tokenize = 'trigram')"
        )
        rows: list[tuple[str, Lang, str, str]] = []
        for lang in _LANGUAGES:
            for path in sorted((store / "docs" / lang).glob("*.md")):
                page = path.read_text()
                title = page.partition("\n")[0].removeprefix("# ")
                rows += [
                    (f"{path.stem}#{part['id']}", lang, f"{title}: {part['title']}", part["text"])
                    for part in _SECTION.finditer(page)
                ]
        for product in load_shop(store).products.values():
            for lang in _LANGUAGES:
                facts = f"{product.price_gel} GEL, {product.weight_g} g."
                text = f"{product.description.in_(lang)} {facts}"
                rows.append((product.sku, lang, product.name.in_(lang), text))
        self._db.executemany("INSERT INTO page VALUES (?, ?, ?, ?)", rows)

    def close(self) -> None:
        self._db.close()

    def search(self, query: str) -> list[dict[str, str]]:
        pieces = {
            word[i : i + 3] for word in _WORD.findall(query.lower()) for i in range(len(word) - 2)
        }
        if not pieces:
            return []
        wanted = " OR ".join(f'"{piece}"' for piece in sorted(pieces))
        found = self._db.execute(
            "SELECT id, title, text FROM page WHERE page MATCH ? ORDER BY bm25(page, 0, 0, 3, 1) "
            "LIMIT ?",
            (wanted, _BEST),
        )
        return [{"id": i, "title": title, "text": text.strip()} for i, title, text in found]

    def reviews(self, sku: str) -> list[dict[str, object]]:
        return [
            {"id": review.id, "stars": review.stars, "text": review.text}
            for review in self._reviews
            if review.sku == sku.strip().upper()
        ]
