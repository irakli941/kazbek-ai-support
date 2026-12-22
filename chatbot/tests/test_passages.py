import json
import re
from pathlib import Path

import pytest
from hypothesis import given
from hypothesis import strategies as st

from chatbot.core.passages import for_language, language_of, parse_page
from chatbot.evals.compare_search import whole_pages
from chatbot.services.shop import load_shop

STORE = Path(__file__).parents[2] / "store"
SHOP = load_shop(STORE)
QUESTIONS = [
    json.loads(line)
    for line in (Path(__file__).parents[1] / "evals/questions.jsonl")
    .read_text("utf-8")
    .splitlines()
]


def test_a_page_becomes_its_sections() -> None:
    page = "# Returns\n\n## How long {#window}\n30 days.\n\n## Cost {#cost}\nFree.\n"
    first, second = parse_page("returns", "en", page)
    assert (first.id, first.heading, first.text) == ("returns#window", "How long", "30 days.")
    assert second.searchable == "Returns. Cost\nFree."


@pytest.mark.parametrize(
    "broken",
    ["no title", "# Title only\n", "# T\n\n## No id\ntext\n\n## Fine {#fine}\ntext\n"],
)
def test_a_page_with_another_shape_is_refused(broken: str) -> None:
    with pytest.raises(ValueError, match=r"en/x\.md"):
        parse_page("x", "en", broken)


def test_both_languages_have_the_same_sections_and_numbers() -> None:
    english = {p.id: p for p in SHOP if p.lang == "en"}
    for georgian in (p for p in SHOP if p.lang == "ka"):
        original = english[georgian.id]
        assert numbers(georgian.text) == numbers(original.text), georgian.id


def numbers(text: str) -> set[str]:
    """Without 1, 2 and 3, which one language may spell out and the other not."""
    text = re.sub(r"(?<=\d)[ ,](?=\d{3}\b)", "", text).replace(",", ".")
    return set(re.findall(r"\d+(?:\.\d+)?", text)) - {"1", "2", "3"}


def test_georgian_also_searches_pages_that_were_never_translated() -> None:
    georgian = for_language(SHOP, "ka")
    assert {p.lang for p in georgian if p.id.startswith("safe-water#")} == {"en"}
    assert {p.lang for p in georgian if p.id.startswith("returns#")} == {"ka"}
    ids = [p.id for p in georgian]
    assert len(ids) == len(set(ids)) == len(for_language(SHOP, "en"))


def test_whole_pages_keep_every_section() -> None:
    sections = [s for page in whole_pages(SHOP) for s in page.sections]
    assert sorted(sections) == sorted(s for p in SHOP for s in p.sections)


@pytest.mark.parametrize("question", QUESTIONS, ids=lambda q: q["id"])
def test_the_test_set_points_at_real_sections(question: dict[str, object]) -> None:
    if not str(question["id"]).endswith(".latin"):
        assert language_of(str(question["question"])) == question["lang"]
    sections = question["sections"]
    assert isinstance(sections, list)
    assert set(sections) <= {p.id for p in SHOP}


@pytest.mark.parametrize(
    "question", ["გაქვთ Nisli Shell jacket?", "რა ღირს Jokhi Carbon trekking poles?"]
)
def test_a_georgian_question_with_a_long_latin_name_is_georgian(question: str) -> None:
    assert language_of(question) == "ka"


@given(st.text())
def test_every_question_has_a_language(text: str) -> None:
    assert language_of(text) in {"en", "ka"}
