"""The comparison's search is the live chat's, asked once for each question's vector."""

import dataclasses
from collections.abc import Sequence
from pathlib import Path

import pytest

from chatbot.core.latin import LatinGeorgian
from chatbot.core.passages import Passage
from chatbot.evals.live_pages import live_pages, remembering
from chatbot.evals.questions import Question
from chatbot.services.chat_models import ModelError
from chatbot.services.live import EMBEDDER, Vector, fingerprint, pack_vectors
from chatbot.services.pack_live import Vectors

SHOP = [
    Passage("ship#price", "en", "Delivery", "Price", "8 dollars", ("ship#price",)),
    Passage("returns#days", "en", "Returns", "Days", "30 days", ("returns#days",)),
]
LATIN = LatinGeorgian(["რა ღირს"], ["How much is it"])
QUESTIONS = [
    Question(id=f"{n}.en", split="dev", lang="en", question=text, sections=[], facts=[])
    for n, text in enumerate(("What does delivery cost?", "Is it raining?"))
]


def packed(folder: Path, vectors: Sequence[Vector]) -> Path:
    file = folder / "vectors.json"
    made = Vectors(
        fingerprint=fingerprint(SHOP), model=EMBEDDER, count=2, packed=pack_vectors(vectors)
    )
    file.write_text(made.model_dump_json())
    return file


def near(first: Vector) -> list[Vector]:
    return [first, (0.0, 0.0, 1.0)]  # the second question is like no page


def test_a_question_finds_its_page_or_nothing_and_all_vectors_are_asked_for_at_once(
    tmp_path: Path,
) -> None:
    file, asked = packed(tmp_path, [(1.0, 0.0, 0.0), (0.0, 1.0, 0.0)]), list[list[str]]()

    def embed(texts: Sequence[str]) -> list[Vector]:
        asked.append(list(texts))
        return near((1.0, 0.0, 0.0))

    search, _ = live_pages(SHOP, QUESTIONS, LATIN, embed, file)
    assert search(QUESTIONS[0].question, "en")[0].passage.id == "ship#price"
    assert search(QUESTIONS[1].question, "en") == []
    assert asked == [[question.question for question in QUESTIONS]]


def test_what_is_found_is_told_for_each_question(tmp_path: Path) -> None:
    file = packed(tmp_path, [(1.0, 0.0, 0.0), (0.0, 1.0, 0.0)])
    _, found = live_pages(SHOP, QUESTIONS, LATIN, lambda _: near((1.0, 0.0, 0.0)), file)
    assert found["0.en"][0] == "ship#price"
    assert found["1.en"] == []


def test_a_question_is_embedded_once_for_all_models(tmp_path: Path) -> None:
    asked = list[str]()

    def embed(texts: Sequence[str]) -> list[Vector]:
        asked.extend(texts)
        return [(float(len(text)), 0.5) for text in texts]

    first = remembering(embed, tmp_path)(["one", "three", "one"])
    assert remembering(embed, tmp_path)(["three", "seven", "one"])[0] == first[1]
    assert asked == ["one", "three", "seven"]


def test_vectors_of_other_pages_stop_the_run(tmp_path: Path) -> None:
    file = packed(tmp_path, [(1.0, 0.0, 0.0), (0.0, 1.0, 0.0)])
    changed = [dataclasses.replace(SHOP[0], text="9 dollars"), SHOP[1]]
    with pytest.raises(ModelError, match="pack_live"):
        live_pages(changed, QUESTIONS, LATIN, lambda _: near((1.0, 0.0, 0.0)), file)


def test_vectors_of_another_search_model_stop_the_run(tmp_path: Path) -> None:
    file = packed(tmp_path, [(1.0, 0.0, 0.0), (0.0, 1.0, 0.0)])
    file.write_text(file.read_text().replace(EMBEDDER, "@cf/another"))
    with pytest.raises(ModelError, match="pack_live"):
        live_pages(SHOP, QUESTIONS, LATIN, lambda _: near((1.0, 0.0, 0.0)), file)
