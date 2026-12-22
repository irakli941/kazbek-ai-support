import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from chatbot.evals.labeling import Item, Label, Labels, create_app
from chatbot.evals.questions import HERE, read_lines

ITEM = {
    "id": "a",
    "lang": "en",
    "question": "How long?",
    "answer": "30 days [1].",
    "sources": [{"title": "Returns", "text": "30 days."}],
    "claude": True,
    "why": "The page says 30 days.",
}


@pytest.fixture
def files(tmp_path: Path) -> tuple[Path, Path]:
    items = tmp_path / "to_label.jsonl"
    items.write_text(json.dumps(ITEM) + "\n", "utf-8")
    return items, tmp_path / "labels.jsonl"


def page(files: tuple[Path, Path]) -> TestClient:
    return TestClient(create_app(Labels(*files)), base_url="http://localhost")


def test_claudes_label_only_shows_after_your_own(files: tuple[Path, Path]) -> None:
    before = page(files).get("/api/items").json()[0]
    assert (before["backed"], before["claude"], before["why"]) == (None, None, None)
    after = page(files).post("/api/labels", json={"id": "a", "backed": False}).json()
    assert (after["backed"], after["claude"], after["why"]) == (False, True, ITEM["why"])


def test_a_label_survives_a_restart_and_can_be_changed(files: tuple[Path, Path]) -> None:
    page(files).post("/api/labels", json={"id": "a", "backed": False})
    assert page(files).get("/api/items").json()[0]["backed"] is False
    page(files).post("/api/labels", json={"id": "a", "backed": True})
    assert files[1].read_text("utf-8") == '{"id":"a","backed":true,"labeler":"person"}\n'


def test_a_models_label_neither_leads_a_person_nor_gives_way_to_theirs(
    files: tuple[Path, Path],
) -> None:
    model = '{"id":"a","backed":true,"labeler":"some model"}'
    files[1].write_text(model + "\n", "utf-8")
    before = page(files).get("/api/items").json()[0]
    assert (before["backed"], before["claude"], before["why"]) == (None, None, None)
    page(files).post("/api/labels", json={"id": "a", "backed": False})
    assert read_lines(files[1]) == [model, '{"id":"a","backed":false,"labeler":"person"}']
    assert Labels(*files).pairs() == {"some model": [(True, True)], "person": [(False, True)]}


def test_every_answer_to_label_has_a_label_that_says_who_gave_it() -> None:
    items = [Item.model_validate_json(line) for line in read_lines(HERE / "to_label.jsonl")]
    labels = [Label.model_validate_json(line) for line in read_lines(HERE / "labels.jsonl")]
    assert {label.id for label in labels} == {item.id for item in items}
    assert all("labeler" in label.model_fields_set for label in labels)


def test_a_label_for_nothing_is_refused(files: tuple[Path, Path]) -> None:
    assert page(files).post("/api/labels", json={"id": "b", "backed": True}).status_code == 404
