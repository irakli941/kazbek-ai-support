"""The long runs: what they save, and what they do when a question goes wrong."""

import dataclasses
import json
from collections.abc import Callable, Sequence
from pathlib import Path

import httpx
import pytest

from chatbot.core.hits import Hit
from chatbot.core.latin import LatinGeorgian
from chatbot.core.passages import Lang, Passage
from chatbot.evals import measure_answers
from chatbot.evals.grading import Grade, Graded, sheet_id
from chatbot.evals.measure_answers import (
    Run,
    Used,
    fingerprint,
    in_turns,
    judge,
    marks,
    measured,
    read,
    save_scores,
)
from chatbot.evals.measure_answers import collect as collect_marked
from chatbot.evals.questions import Question
from chatbot.services.assistant import Assistant
from chatbot.services.chat_models import A_DAY, ChatModel, ModelError
from chatbot.services.settings import Settings

PRICE = Passage("ship#price", "en", "Delivery", "Price", "$8", ("ship#price",))
QUESTIONS = [
    Question(id=f"{n}.en", split="dev", lang="en", question=f"How much {n}?", sections=[], facts=[])
    for n in (1, 2)
]


@pytest.fixture(autouse=True)
def no_grades(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """The real grades stay out of the tests: a test that wants some writes its own."""
    monkeypatch.setattr("chatbot.evals.measure_answers.GRADING", tmp_path)


def model(answer: Callable[[str], httpx.Response], name: str = "m") -> ChatModel:
    def respond(request: httpx.Request) -> httpx.Response:
        return answer(json.loads(request.content)["messages"][1]["content"])

    return ChatModel(name, "http://x", 1, transport=httpx.MockTransport(respond))


def assistant(answer: Callable[[str], httpx.Response]) -> Assistant:
    def search(question: str, lang: Lang) -> list[Hit]:  # noqa: ARG001 - the shape of a search
        return [Hit(PRICE, 0.9)]

    return Assistant(search, [model(answer)], LatinGeorgian(["რა ღირს"], ["How much is it"]))


def collect(
    assistant: Assistant, questions: Sequence[Question], file: Path, settings: str, used: Used
) -> None:
    collect_marked(assistant, questions, file, marks(questions, settings, {}), used)


def says(text: str, finish: str = "stop") -> httpx.Response:
    choice = {"message": {"content": text}, "finish_reason": finish}
    return httpx.Response(200, json={"choices": [choice]})


def test_a_question_the_model_cant_answer_is_saved_as_failed_and_the_run_goes_on(
    tmp_path: Path,
) -> None:
    def cut_off_once(question: str) -> httpx.Response:
        return says("8", "length") if "1" in question else says("$8 [1].")

    collect(assistant(cut_off_once), QUESTIONS, tmp_path / "a.jsonl", "now", Used())
    assert [a.kind for a in read(tmp_path / "a.jsonl").values()] == ["failed", "answer"]


def test_only_answers_from_the_same_settings_are_kept(tmp_path: Path) -> None:
    asked: list[str] = []

    def count(question: str) -> httpx.Response:
        asked.append(question)
        return says("$8 [1].")

    for settings, total in (("old", 2), ("old", 2), ("new", 4)):
        collect(assistant(count), QUESTIONS, tmp_path / "a.jsonl", settings, Used())
        assert len(asked) == total


def test_a_changed_model_prompt_or_page_changes_the_settings() -> None:
    first, second = (model(lambda _: says(""), name) for name in ("m", "n"))
    edited = dataclasses.replace(PRICE, text="$9")
    prints = {
        fingerprint(first, "rules", [PRICE]),
        fingerprint(second, "rules", [PRICE]),
        fingerprint(first, "plain", [PRICE]),
        fingerprint(first, "rules", [edited]),
    }
    assert len(prints) == 4
    assert fingerprint(first, "rules", [PRICE]) in prints


def test_a_changed_question_is_asked_again(tmp_path: Path) -> None:
    file = tmp_path / "a.jsonl"
    collect(assistant(lambda _: says("$8 [1].")), QUESTIONS, file, "now", Used())
    changed = [QUESTIONS[0], QUESTIONS[1].model_copy(update={"question": "How much is 2?"})]
    collect(assistant(lambda _: says("$9 [1].")), changed, file, "now", Used())
    assert [a.text for a in read(file).values()] == ["$8 [1].", "$9 [1]."]


def test_only_a_question_that_finds_other_pages_is_asked_again(tmp_path: Path) -> None:
    file, asked = tmp_path / "a.jsonl", list[str]()

    def count(question: str) -> httpx.Response:
        asked.append(question)
        return says("8 GEL [1].")

    for pages in ({"1.en": ["a"], "2.en": ["b"]}, {"1.en": ["a"], "2.en": ["b", "a"]}):
        now = marks(QUESTIONS, "now", pages)
        collect_marked(assistant(count), QUESTIONS, file, now, Used())
    assert ["1" in one for one in asked] == [True, False, False]


def test_the_last_scores_stay_until_a_model_answered_every_question(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("chatbot.evals.measure_answers.RESULTS", tmp_path)
    scores = tmp_path / "dev-scores.jsonl"
    last = """{"model":"m","question":"1.en","group":"en","right":true,"seconds":0.0,\
"prompt_tokens":0,"completion_tokens":0,"date":"2026-12-21"}\n"""
    scores.write_text(last)
    monkeypatch.setattr("chatbot.evals.measure_answers.load_questions", lambda: QUESTIONS)
    half = tmp_path / "dev" / "m, rules, live search.jsonl"
    collect(assistant(lambda _: says("8 GEL [1].")), QUESTIONS[:1], half, "now", Used())
    save_scores("dev")
    assert scores.read_text() == last
    collect(assistant(lambda _: says("8 GEL [1].")), QUESTIONS, half, "now", Used())
    save_scores("dev")
    assert len(scores.read_text().splitlines()) == 2


def test_grades_decide_what_is_right_once_there_are_any(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("chatbot.evals.measure_answers.RESULTS", tmp_path)
    monkeypatch.setattr("chatbot.evals.measure_answers.load_questions", lambda: QUESTIONS)
    for name in ("graded", "waits"):
        file = tmp_path / "dev" / f"{name}, rules, live search.jsonl"
        collect(assistant(lambda _: says("$8 [1].")), QUESTIONS, file, "now", Used())
    save_scores("dev")
    before = (tmp_path / "dev-scores.jsonl").read_text()
    assert before.count('"right":false') == 4  # no grades yet, and the word check says no
    answers = read(tmp_path / "dev" / "graded, rules, live search.jsonl")
    grade_of: dict[int, Grade] = {1: "partly", 2: "right_refusal"}
    grades = [
        Graded(
            id=sheet_id("graded", answers[f"{n}.en"]),
            grade=grade,
            backed=True,
            same_language=True,
            why="",
        ).model_dump_json()
        for n, grade in grade_of.items()
    ]
    (tmp_path / "dev-grades.jsonl").write_text("".join(f"{x}\n" for x in grades))
    save_scores("dev")
    lines = [json.loads(x) for x in (tmp_path / "dev-scores.jsonl").read_text().splitlines()]
    assert [(x["model"], x["right"]) for x in lines] == [("graded", False), ("graded", True)]


def test_a_try_that_hung_counts_in_the_answers_time(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Else a model that hangs and is asked again would look fast."""
    now, tries = [0.0], list[str]()
    monkeypatch.setattr("time.perf_counter", lambda: now[0])
    monkeypatch.setattr("time.sleep", lambda _: None)

    def hangs_once(question: str) -> httpx.Response:
        tries.append(question)
        now[0] += 60 if len(tries) == 1 else 2
        if len(tries) == 1:
            message = "slow"
            raise httpx.ReadTimeout(message)
        return says("$8 [1].")

    file = tmp_path / "a.jsonl"
    collect(assistant(hangs_once), QUESTIONS, file, "now", Used())
    assert [answer.seconds for answer in read(file).values()] == [62, 2]


def test_a_question_that_hung_before_a_stop_keeps_that_time(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    now, tries = [0.0], list[str]()
    monkeypatch.setattr("time.perf_counter", lambda: now[0])
    monkeypatch.setattr("time.sleep", lambda _: None)

    def host_gives_up_then_the_day_ends(question: str) -> httpx.Response:
        tries.append(question)
        now[0] += 40 if len(tries) == 1 else 2
        return {1: httpx.Response(504), 2: DAY_USED_UP["cloudflare"]}.get(
            len(tries), says("$8 [1].")
        )

    file, slow = tmp_path / "a.jsonl", assistant(host_gives_up_then_the_day_ends)
    with pytest.raises(ModelError):
        collect(slow, QUESTIONS, file, "now", Used())
    collect(slow, QUESTIONS, file, "now", Used())
    assert [answer.seconds for answer in read(file).values()] == [42, 2]
    assert [one.name for one in tmp_path.iterdir()] == ["a.jsonl"]


def test_models_take_turns_and_each_question_starts_with_another(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    asked, pauses = list[str](), list[float]()
    monkeypatch.setattr("time.sleep", pauses.append)

    def one(name: str) -> Run:
        def answer(question: str) -> httpx.Response:
            asked.append(f"{name}{'1' if '1' in question else '2'}")
            return says("$8 [1].")

        return Run(assistant(answer), tmp_path / f"{name}.jsonl", marks(QUESTIONS, "now", {}))

    assert not list(in_turns([one("a"), one("b")], QUESTIONS, Used(), 2))
    assert asked == ["a1", "b1", "b2", "a2"]
    assert pauses == [2, 2, 2, 2]


def test_taking_turns_asks_again_what_was_answered_about_an_older_shop(tmp_path: Path) -> None:
    file = tmp_path / "a.jsonl"
    collect(assistant(lambda _: says("$8 [1].")), QUESTIONS, file, "old", Used())
    today = Run(assistant(lambda _: says("$9 [1].")), file, marks(QUESTIONS, "now", {}))
    assert not list(in_turns([today], QUESTIONS, Used(), 0))
    assert [answer.text for answer in read(file).values()] == ["$9 [1].", "$9 [1]."]


def test_a_model_that_stops_leaves_the_others_their_turns(tmp_path: Path) -> None:
    gone = Run(
        assistant(lambda _: httpx.Response(404)), tmp_path / "a.jsonl", marks(QUESTIONS, "now", {})
    )
    works = Run(
        assistant(lambda _: says("$8 [1].")), tmp_path / "b.jsonl", marks(QUESTIONS, "now", {})
    )
    stopped = [run for run, _ in in_turns([gone, works], QUESTIONS, Used(), 0)]
    assert stopped == [gone]
    assert len(read(works.path)) == 2


def test_every_model_of_a_run_gets_the_same_time_to_answer() -> None:
    names = ["@cf/google/gemma-4-26b-a4b-it", "gemini-3.5-flash-lite"]
    assert {one.timeout for one in measured(Settings(), names)} == {60}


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
    collect(assistant(lambda _: says("$8 [1].")), QUESTIONS[:1], file, "old-shop.now", Used())
    no_complaint = model(lambda _: says('{"unsupported": []}'))
    judge(no_complaint, file, {"en/ship#price": "9 GEL"}, "new-shop", Used())
    assert read(file)["1.en"].verdict is None


def test_a_judge_that_fails_leaves_no_verdict_of_another(tmp_path: Path) -> None:
    file, texts = tmp_path / "a.jsonl", {"en/ship#price": "8 GEL"}
    collect(assistant(lambda _: says("$8 [1].")), QUESTIONS[:1], file, "shop.now", Used())
    judge(model(lambda _: says('{"unsupported": []}'), "first"), file, texts, "shop", Used())
    judge(model(lambda _: says("Looks fine."), "second"), file, texts, "shop", Used())
    assert read(file)["1.en"].verdict is None


def test_an_answer_is_judged_again_by_another_judge(tmp_path: Path) -> None:
    file = tmp_path / "a.jsonl"
    collect(assistant(lambda _: says("$8 [1].")), QUESTIONS[:1], file, "shop.now", Used())
    for name in ("first", "second"):
        judge(
            model(lambda _: says('{"unsupported": []}'), name),
            file,
            {"en/ship#price": "$8"},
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


def test_an_answer_stays_right_when_the_shop_changes_its_price_later(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(measure_answers, "RESULTS", tmp_path)

    def expect(price: str) -> str:
        asked = [QUESTIONS[0].model_copy(update={"facts": [price], "sections": ["ship#price"]})]
        monkeypatch.setattr(measure_answers, "load_questions", lambda: asked)
        save_scores("dev")
        return (tmp_path / "dev-scores.jsonl").read_text()

    file = tmp_path / "dev" / "m, rules, live search.jsonl"
    collect(assistant(lambda _: says("$8 [1].")), QUESTIONS[:1], file, "now", Used())
    first = expect("$8")
    assert '"right":true' in first
    assert expect("$9") == first
