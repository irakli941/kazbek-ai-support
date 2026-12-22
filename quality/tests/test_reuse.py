"""The reuse of kept replies, against a chatbot that says what the test wants."""

import json
from pathlib import Path

import httpx2
import pytest

from quality.evals.near import Pair
from quality.evals.reuse import ask_all, load, table
from quality.services.parts import NotAnsweredError, Part

GEMMA = "Gemma 4 26B"
PAIRS = [
    Pair(id="same.en", split="test", lang="en", same=True, one="a", other="a again"),
    Pair(id="other.en", split="test", lang="en", same=False, one="b", other="not b"),
]


def chatbot(asked: list[str], *, refuses: str = "", model: str = GEMMA) -> Part:
    def answer(request: httpx2.Request) -> httpx2.Response:
        question = json.loads(request.content)["question"]
        if question == refuses:
            return httpx2.Response(503)
        asked.append(question)
        kept = question == "a again"
        use = {"name": model, "kept": kept, "dollars": 0.0 if kept else 0.002}
        return httpx2.Response(200, json={"text": "8", "model": use, "seconds": 0.5 if kept else 2})

    return Part("http://127.0.0.1:1", httpx2.MockTransport(answer))


def test_a_stopped_run_keeps_its_pairs_and_the_next_start_asks_only_the_rest(
    tmp_path: Path,
) -> None:
    file, asked = tmp_path / "reuse.jsonl", list[str]()
    with pytest.raises(NotAnsweredError, match="said HTTP 503") as stopped:
        ask_all(chatbot(asked, refuses="not b"), PAIRS, GEMMA, file)
    assert stopped.value.limit
    assert list(load(file)) == ["same.en"]
    assert "NOT FINISHED" in next(table(load(file), PAIRS))

    asked.clear()
    ask_all(chatbot(asked), PAIRS, GEMMA, file)
    assert asked == ["b", "not b"]
    rows = list(table(load(file), PAIRS))
    assert "| the same question | en | 1/1 = 100% (21-100) | 2.0 / 0.5 | $2.000 / $0.000 |" in rows
    assert "| only alike | en | 0/1 = 0% (0-79) | 2.0 / 0.0 | $2.000 / $0.000 |" in rows


def test_another_models_reply_is_not_saved(tmp_path: Path) -> None:
    file = tmp_path / "reuse.jsonl"
    with pytest.raises(NotAnsweredError, match=r"GLM 4\.7 Flash answered, not Gemma 4 26B"):
        ask_all(chatbot([], model="GLM 4.7 Flash"), PAIRS, GEMMA, file)
    assert load(file) == {}
