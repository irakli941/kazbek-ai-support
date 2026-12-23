"""The numbers on the dashboard are still the ones in the saved runs."""

import json
from pathlib import Path

import pytest

from quality.core.catalog import GPT_OSS
from quality.core.routes import ROUTES
from quality.evals.bring import (
    AGENT,
    CHATBOT,
    CLOSE_CALLS,
    agent_run,
    answer_sheet,
    labeled_answers,
    model_run,
)
from quality.evals.judges import load, rows
from quality.evals.labeled import load_labeled
from quality.services.measured import RESULTS, JudgeRun, load_measured

pytestmark = pytest.mark.skipif(not CHATBOT.exists(), reason="this part runs without the others")


def test_the_labels_are_the_chatbots() -> None:
    items = load_labeled()
    assert items == labeled_answers()
    assert (len(items), sum(one.backed for one in items)) == (40, 29)
    assert {one.id for one in items if one.close_call} == CLOSE_CALLS


def test_a_label_made_on_the_page_never_replaces_a_reference_label(tmp_path: Path) -> None:
    labels = (CHATBOT / "labels.jsonl").read_text("utf-8")
    first = load_labeled()[0]
    turned = {"id": first.id, "backed": not first.backed, "kept_as": "page"}
    (tmp_path / "labels.jsonl").write_text(labels + json.dumps(turned) + "\n", "utf-8")
    (tmp_path / "to_label.jsonl").write_text(
        (CHATBOT / "to_label.jsonl").read_text("utf-8"), "utf-8"
    )
    assert labeled_answers(tmp_path) == load_labeled()


def test_the_models_numbers_are_the_chatbots() -> None:
    models = load_measured().models
    assert models is not None
    assert models == model_run(models.split)
    assert load_measured().practice == model_run("dev")


def test_every_answer_a_reader_can_open_is_the_saved_one() -> None:
    saved = load_measured()
    assert saved.answers == answer_sheet()
    assert saved.practice is not None
    counted = {
        one.model: sum(answer.right for answer in one.answers) for one in saved.answers.models
    }
    assert counted == {
        row.model: row.right.hits for row in saved.practice.rows if row.lang == "all"
    }


@pytest.mark.skipif(not AGENT.exists(), reason="this part runs without the others")
def test_the_order_agents_numbers_are_the_agents() -> None:
    assert load_measured().agent == agent_run()


def test_the_page_gets_all_seven_models_and_the_three_that_went_on() -> None:
    measured = load_measured()
    assert measured.practice is not None
    assert measured.models is not None
    asked = [
        {row.model: row.questions for row in run.rows if row.lang == "all"}
        for run in (measured.practice, measured.models)
    ]
    assert [set(each.values()) for each in asked] == [{102}, {195}]
    assert (len(asked[0]), len(asked[1])) == (7, 3)
    assert asked[1].keys() < asked[0].keys()


def test_the_judges_numbers_come_from_the_saved_verdicts() -> None:
    judges = JudgeRun.model_validate_json((RESULTS / "judges.json").read_text("utf-8"))
    counted = sorted(rows(load(), load_labeled()), key=lambda one: -one.kappa)
    assert judges.rows == counted
    assert [one.chosen for one in counted] == [True] + [False] * (len(counted) - 1)


def test_every_model_of_the_comparison_gets_its_rows(tmp_path: Path) -> None:
    saved = [
        "gemini-3.5-flash-lite",
        "gemma-4-26b-a4b-it",
        "glm-4.7-flash",
        "deepseek-v4.1-flash-1214",
        "gpt-oss-120b",
        "glm-5.3",
        "qwen3.8-27b",
    ]
    (tmp_path / "results").mkdir()
    (tmp_path / "results" / "test-scores.jsonl").write_text(
        "".join(
            f'{{"model":"{model}","question":"q.en","group":"en","right":true,"seconds":1.5,'
            '"prompt_tokens":400,"completion_tokens":30,"date":"2026-12-22"}\n'
            for model in saved
        ),
        "utf-8",
    )
    rows = model_run("test", tmp_path).rows
    assert [row.model for row in rows if row.lang == "all"] == [
        "Gemini 3.5 Flash-Lite",
        "Gemma 4 26B",
        "GLM 4.7 Flash",
        "DeepSeek V4.1 Flash",
        "gpt-oss-120b",
        "GLM 5.3",
        "Qwen 3.8 27B",
    ]


def test_practice_answers_take_their_time_from_the_run_in_turns(tmp_path: Path) -> None:
    """The run that asked one model after another also timed how busy each one's host was."""
    times = tmp_path / "results" / "times"
    times.mkdir(parents=True)
    for split in ("dev", "test"):
        (tmp_path / "results" / f"{split}-scores.jsonl").write_text(
            "".join(
                f'{{"model":"gpt-oss-120b","question":"{question}.en","group":"en","right":true,'
                '"seconds":20.6,"prompt_tokens":400,"completion_tokens":30,"date":"2026-12-22"}\n'
                for question in ("a", "b")
            ),
            "utf-8",
        )
    (times / "gpt-oss-120b, rules, live search.jsonl").write_text('{"id":"a.en","seconds":1.5}\n')
    practice, held_back = model_run("dev", tmp_path).rows[0], model_run("test", tmp_path).rows[0]
    assert (practice.right.of, practice.p50, practice.p95) == (2, 1.5, 1.5)
    assert held_back.p95 == 20.6


def test_the_model_of_the_public_demo_is_marked(tmp_path: Path) -> None:
    (tmp_path / "results").mkdir()
    (tmp_path / "results" / "test-scores.jsonl").write_text(
        "".join(
            f'{{"model":"{model.rsplit("/", 1)[-1]}","question":"q.en","group":"en","right":true,'
            '"seconds":1.5,"prompt_tokens":400,"completion_tokens":30,"date":"2026-12-22"}\n'
            for model in (ROUTES["chatbot"].demo[0], GPT_OSS)
        ),
        "utf-8",
    )
    assert [row.chosen for row in model_run("test", tmp_path).rows if row.lang == "all"] == [
        True,
        False,
    ]
