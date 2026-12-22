"""The long runs: what they save, and what they do when a question goes wrong."""

import dataclasses
import json
from collections.abc import Callable
from pathlib import Path

import httpx
import pytest

from chatbot.core.hits import Hit
from chatbot.core.latin import LatinGeorgian
from chatbot.core.passages import Lang, Passage
from chatbot.evals.measure_answers import Used, collect, fingerprint, judge, read
from chatbot.evals.questions import Question
from chatbot.services.assistant import Assistant
from chatbot.services.chat_models import A_DAY, ChatModel, ModelError

PRICE = Passage("ship#price", "en", "Delivery", "Price", "8 GEL", ("ship#price",))
QUESTIONS = [
    Question(id=f"{n}.en", split="dev", lang="en", question=f"How much {n}?", sections=[], facts=[])
    for n in (1, 2)
]


def model(answer: Callable[[str], httpx.Response], name: str = "m") -> ChatModel:
    def respond(request: httpx.Request) -> httpx.Response:
        return answer(json.loads(request.content)["messages"][1]["content"])

    return ChatModel(name, "http://x", 1, transport=httpx.MockTransport(respond))


def assistant(answer: Callable[[str], httpx.Response]) -> Assistant:
    def search(question: str, lang: Lang) -> list[Hit]:  # noqa: ARG001 - the shape of a search
        return [Hit(PRICE, 0.9)]

    return Assistant(search, [model(answer)], LatinGeorgian(["რა ღირს"], ["How much is it"]))


def says(text: str, finish: str = "stop") -> httpx.Response:
    choice = {"message": {"content": text}, "finish_reason": finish}
    return httpx.Response(200, json={"choices": [choice]})


def test_a_question_the_model_cant_answer_is_saved_as_failed_and_the_run_goes_on(
    tmp_path: Path,
) -> None:
    def cut_off_once(question: str) -> httpx.Response:
        return says("8", "length") if "1" in question else says("8 GEL [1].")

    collect(assistant(cut_off_once), QUESTIONS, tmp_path / "a.jsonl", "now", Used())
    assert [a.kind for a in read(tmp_path / "a.jsonl").values()] == ["failed", "answer"]


def test_only_answers_from_the_same_settings_are_kept(tmp_path: Path) -> None:
    asked: list[str] = []

    def count(question: str) -> httpx.Response:
        asked.append(question)
        return says("8 GEL [1].")

    for settings, total in (("old", 2), ("old", 2), ("new", 4)):
        collect(assistant(count), QUESTIONS, tmp_path / "a.jsonl", settings, Used())
        assert len(asked) == total


def test_a_changed_model_prompt_or_page_changes_the_settings() -> None:
    first, second = (model(lambda _: says(""), name) for name in ("m", "n"))
    edited = dataclasses.replace(PRICE, text="9 GEL")
    prints = {
        fingerprint(first, "rules", 0, [PRICE]),
        fingerprint(second, "rules", 0, [PRICE]),
        fingerprint(first, "plain", 0, [PRICE]),
        fingerprint(first, "rules", 0.05, [PRICE]),
        fingerprint(first, "rules", 0, [edited]),
    }
    assert len(prints) == 5
    assert fingerprint(first, "rules", 0, [PRICE]) in prints


def test_a_changed_question_is_asked_again(tmp_path: Path) -> None:
    file = tmp_path / "a.jsonl"
    collect(assistant(lambda _: says("8 GEL [1].")), QUESTIONS, file, "now", Used())
    changed = [QUESTIONS[0], QUESTIONS[1].model_copy(update={"question": "How much is 2?"})]
    collect(assistant(lambda _: says("9 GEL [1].")), changed, file, "now", Used())
    assert [a.text for a in read(file).values()] == ["8 GEL [1].", "9 GEL [1]."]


@pytest.mark.parametrize("status", [400, 401, 403, 404, 410])
def test_a_wrong_key_or_a_model_that_is_gone_stops_the_run(tmp_path: Path, status: int) -> None:
    file = tmp_path / "a.jsonl"
    with pytest.raises(ModelError):
        collect(assistant(lambda _: httpx.Response(status)), QUESTIONS, file, "now", Used())
    assert read(file) == {}


def test_a_line_separator_in_a_reply_does_not_break_the_file(tmp_path: Path) -> None:
    file = tmp_path / "a.jsonl"
    collect(assistant(lambda _: says("8\u2028GEL [1].")), QUESTIONS[:1], file, "now", Used())
    assert read(file)["1.en"].text == "8\u2028GEL [1]."


def test_a_judge_leaves_answers_from_an_older_shop_alone(tmp_path: Path) -> None:
    file = tmp_path / "a.jsonl"
    collect(assistant(lambda _: says("8 GEL [1].")), QUESTIONS[:1], file, "old-shop.now", Used())
    no_complaint = model(lambda _: says('{"unsupported": []}'))
    judge(no_complaint, file, {"en/ship#price": "9 GEL"}, "new-shop", Used())
    assert read(file)["1.en"].verdict is None


def test_a_judge_that_fails_leaves_no_verdict_of_another(tmp_path: Path) -> None:
    file, texts = tmp_path / "a.jsonl", {"en/ship#price": "8 GEL"}
    collect(assistant(lambda _: says("8 GEL [1].")), QUESTIONS[:1], file, "shop.now", Used())
    judge(model(lambda _: says('{"unsupported": []}'), "first"), file, texts, "shop", Used())
    judge(model(lambda _: says("Looks fine."), "second"), file, texts, "shop", Used())
    assert read(file)["1.en"].verdict is None


def test_an_answer_is_judged_again_by_another_judge(tmp_path: Path) -> None:
    file = tmp_path / "a.jsonl"
    collect(assistant(lambda _: says("8 GEL [1].")), QUESTIONS[:1], file, "shop.now", Used())
    for name in ("first", "second"):
        judge(
            model(lambda _: says('{"unsupported": []}'), name),
            file,
            {"en/ship#price": "8 GEL"},
            "shop",
            Used(),
        )
        [answer] = read(file).values()
        assert answer.verdict is not None
        assert answer.verdict.judge == name


def test_a_used_up_allowance_stops_the_run(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("time.sleep", lambda _: None)
    with pytest.raises(ModelError):
        collect(
            assistant(lambda _: httpx.Response(429)), QUESTIONS, tmp_path / "a.jsonl", "now", Used()
        )
    assert read(tmp_path / "a.jsonl") == {}


DAY_USED_UP = {
    "google": httpx.Response(429, text="Quota exceeded: requests per day, limit 500"),
    "cloudflare": httpx.Response(429, text="you have used up your daily free allocation"),
    "cloudflare, another status": httpx.Response(403, text="used up your daily free allocation"),
}


@pytest.mark.parametrize("provider", DAY_USED_UP)
def test_a_used_up_day_stops_at_once_and_the_next_start_asks_only_the_rest(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, provider: str
) -> None:
    def no_waiting(seconds: float) -> None:
        raise AssertionError(seconds)

    monkeypatch.setattr("time.sleep", no_waiting)
    file, asked, allowance = tmp_path / "a.jsonl", list[str](), 1

    def limited(question: str) -> httpx.Response:
        if len(asked) >= allowance:
            return DAY_USED_UP[provider]
        asked.append(question)
        return says("8 GEL [1].")

    first = Used()
    with pytest.raises(ModelError) as stopped:
        collect(assistant(limited), QUESTIONS, file, "now", first)
    assert stopped.value.retry_after == A_DAY
    assert (list(read(file)), first.calls) == (["1.en"], 1)

    allowance = 2  # the next day
    second = Used()
    collect(assistant(limited), QUESTIONS, file, "now", second)
    assert asked == ["How much 1?", "How much 2?"]
    assert ([a.kind for a in read(file).values()], second.calls) == (["answer", "answer"], 1)


def test_what_a_run_used_is_one_line(tmp_path: Path) -> None:
    def with_tokens(_: str) -> httpx.Response:
        choice = {"message": {"content": "8 GEL [1]."}, "finish_reason": "stop"}
        usage = {"prompt_tokens": 600, "completion_tokens": 30}
        return httpx.Response(200, json={"choices": [choice], "usage": usage})

    used = Used()
    collect(assistant(with_tokens), QUESTIONS, tmp_path / "a.jsonl", "now", used)
    assert str(used) == "USED 2 1200 60"
