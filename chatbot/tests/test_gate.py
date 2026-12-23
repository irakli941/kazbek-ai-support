from collections.abc import Sequence
from pathlib import Path

import pytest

from chatbot.evals.gate import saved_vectors, worse
from chatbot.services.chat_models import ModelError
from chatbot.services.live import EMBEDDER, Vector


def test_one_lost_question_stops_the_merge() -> None:
    baseline = {"ka": {"hit_at_5": 23 / 24}}
    assert worse(baseline, {"ka": {"hit_at_5": 22 / 24}}) == ["ka hit_at_5: 0.917, was 0.958"]


def test_a_better_search_and_a_tiny_drop_pass() -> None:
    assert worse({"en": {"mrr": 0.9}}, {"en": {"mrr": 0.95}}) == []
    assert worse({"en": {"mrr": 0.9}}, {"en": {"mrr": 0.89}}) == []


def test_a_saved_question_asks_no_model_and_a_new_one_says_what_to_do(tmp_path: Path) -> None:
    file = tmp_path / "vectors.json"
    asked = list[str]()

    def ask(texts: Sequence[str]) -> list[Vector]:
        asked.extend(texts)
        return [(float(len(text)), 0.5) for text in texts]

    first = saved_vectors(file, ask)(["one", "three"])
    assert saved_vectors(file, None)(["three", "one"]) == first[::-1]
    with pytest.raises(ModelError, match=r"'seven'.*--vectors"):
        saved_vectors(file, None)(["one", "seven"])
    assert saved_vectors(file, ask)(["one", "seven"])[0] == first[0]
    assert asked == ["one", "three", "seven"]
    assert "three" not in file.read_text()  # a question that is gone leaves nothing behind


def test_vectors_of_another_model_are_not_used(tmp_path: Path) -> None:
    file = tmp_path / "vectors.json"
    saved_vectors(file, lambda texts: [(1.0, 0.0) for _ in texts])(["one"])
    file.write_text(file.read_text().replace(EMBEDDER, "@cf/another"))
    with pytest.raises(ModelError, match="--vectors"):
        saved_vectors(file, None)(["one"])
