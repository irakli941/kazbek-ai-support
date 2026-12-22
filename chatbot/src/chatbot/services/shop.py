"""Reads the shop's files (store/) and refuses ones that don't have the shape we expect."""

from collections.abc import Sequence
from pathlib import Path

from pydantic import BaseModel, TypeAdapter

from chatbot.core.latin import LatinGeorgian
from chatbot.core.passages import Lang, Passage, parse_page

_LANGUAGES: tuple[Lang, ...] = ("en", "ka")


class _InBothLanguages(BaseModel):
    en: str
    ka: str


class _Product(BaseModel):
    sku: str
    category: str
    name: _InBothLanguages
    price_gel: int
    weight_g: int
    description: _InBothLanguages


_PRODUCTS = TypeAdapter(list[_Product])
_PRODUCT_PAGE = {"en": "Products", "ka": "პროდუქტები"}


def _product_passage(product: _Product, lang: Lang) -> Passage:
    text = product.description.model_dump()[lang]
    facts = {
        "en": f"Price: {product.price_gel} GEL. Weight: {product.weight_g} g.",
        "ka": f"ფასი: {product.price_gel} ლარი. წონა: {product.weight_g} გ.",
    }
    return Passage(
        id=product.sku,
        lang=lang,
        page=_PRODUCT_PAGE[lang],
        heading=product.name.model_dump()[lang],
        text=f"{text} {facts[lang]}",
        sections=(product.sku,),
    )


def load_shop(store: Path) -> list[Passage]:
    products = _PRODUCTS.validate_json((store / "products.json").read_bytes())
    passages: list[Passage] = []
    for lang in _LANGUAGES:
        for page in sorted((store / "docs" / lang).glob("*.md")):
            passages += parse_page(page.stem, lang, page.read_text(encoding="utf-8"))
        passages += [_product_passage(product, lang) for product in products]
    return passages


def latin_reader(shop: Sequence[Passage]) -> LatinGeorgian:
    texts = {lang: [p.searchable for p in shop if p.lang == lang] for lang in _LANGUAGES}
    return LatinGeorgian(texts["ka"], texts["en"])
