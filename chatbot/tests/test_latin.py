"""Georgian in Latin letters. The shop's own files teach the reader, as they do in the program."""

import re
from pathlib import Path

import pytest
from hypothesis import given
from hypothesis import strategies as st

from chatbot.core.latin import LatinGeorgian
from chatbot.services.shop import latin_reader, load_shop


@pytest.fixture(scope="module")
def reader() -> LatinGeorgian:
    return latin_reader(load_shop(Path(__file__).parents[2] / "store"))


@pytest.mark.parametrize(
    ("typed", "meant"),
    [
        ("ra girs mitana?", "რა ღირს მიტანა?"),
        ("ramdeni dge maqvs dasabruneblad", "რამდენი დღე მაქვს დასაბრუნებლად"),
        ("ramdeni dghe makvs dasabruneblad", "რამდენი დღე მაქვს დასაბრუნებლად"),
        ("garantia ramden xans moqmedebs", "გარანტია რამდენ ხანს მოქმედებს"),
        ("fasi?", "ფასი?"),
        ("wi-fi gaqvt magaziashi?", "wi-fi გაქვთ მაღაზიაში?"),
        ("Gore-Tex qurtuki gaqvt?", "Gore-Tex ქურთუკი გაქვთ?"),
        ("Kazbek sad aris?", "Kazbek სად არის?"),
        ("vin daaarsa Kazbek?", "ვინ დააარსა Kazbek?"),
        ("Kazbek-is fasi?", "Kazbek-ის ფასი?"),
    ],
)
def test_different_ways_to_type_the_same(reader: LatinGeorgian, typed: str, meant: str) -> None:
    assert reader.is_georgian(typed)
    assert reader.to_georgian(typed) == meant


@pytest.mark.parametrize(
    "question",
    [
        "How long is the warranty?",
        "Do you ship to Batumi?",
        "Kids?",
        "jobs?",
        "ski boots",
        "ski poles",
        "pajamas",
        "is it vegan?",
        "wi-fi?",
        "Kazbek",
        "რა ღირს მიტანა?",
        "",
        "123",
        "!?",
    ],
)
def test_other_questions_are_left_alone(reader: LatinGeorgian, question: str) -> None:
    assert not reader.is_georgian(question)


def test_a_name_keeps_its_letters_and_loses_only_the_ending(reader: LatinGeorgian) -> None:
    assert reader.to_georgian("Trail Club-is wevri var") == "Trail Club-ის წევრი ვარ"


@given(st.text(max_size=60))
def test_any_text_can_be_read(reader: LatinGeorgian, text: str) -> None:
    """Never fails, and changes nothing but plain Latin letters."""
    reader.is_georgian(text)
    kept = re.compile(r"[a-zA-Zა-ჰ]+")
    assert kept.sub("", reader.to_georgian(text)) == kept.sub("", text)
