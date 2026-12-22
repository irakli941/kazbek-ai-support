"""The shop's pages as passages: the unit that is searched, given to the model and cited."""

import re
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Literal

type Lang = Literal["en", "ka"]

_TITLE = re.compile(r"\A# (?P<title>.+)\n")
_SECTION = re.compile(
    r"^## (?P<heading>.+?) \{#(?P<id>[a-z-]+)\}\n+(?P<body>.+?)(?=^## |\Z)",
    re.MULTILINE | re.DOTALL,
)


@dataclass(frozen=True, slots=True)
class Passage:
    id: str  # "returns#window" for a section, the SKU for a product
    lang: Lang
    page: str
    heading: str
    text: str
    sections: tuple[str, ...]

    @property
    def searchable(self) -> str:
        return f"{self.page}. {self.heading}\n{self.text}"


def parse_page(name: str, lang: Lang, markdown: str) -> list[Passage]:
    title = _TITLE.match(markdown)
    found = list(_SECTION.finditer(markdown))
    if title is None or not found or len(found) != markdown.count("\n## "):
        message = f"{lang}/{name}.md: expected '# Title', then sections like '## Heading {{#id}}'"
        raise ValueError(message)
    return [
        Passage(
            id=f"{name}#{section['id']}",
            lang=lang,
            page=title["title"].strip(),
            heading=section["heading"].strip(),
            text=section["body"].strip(),
            sections=(f"{name}#{section['id']}",),
        )
        for section in found
    ]


def for_language(passages: Sequence[Passage], lang: Lang) -> list[Passage]:
    """Passages in the language, plus the English ones that were never translated."""
    translated = {passage.id for passage in passages if passage.lang == lang}
    return [
        passage
        for passage in passages
        if passage.lang == lang or (passage.lang == "en" and passage.id not in translated)
    ]


def small_georgian(text: str) -> str:
    """Georgian capitals, which caps lock types, as the letters the pages are written in."""
    return re.sub(r"[\u1c90-\u1cbf]+", lambda capitals: capitals[0].lower(), text)


def language_of(question: str) -> Lang:
    """One Georgian word is enough: the rest may be a long product name in Latin letters."""
    return "ka" if re.search("[ა-ჿ]{2}", question) else "en"
