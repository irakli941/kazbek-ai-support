"""The numbers on the dashboard are still the ones in the saved runs."""

from pathlib import Path

import pytest

from quality.evals.bring import CHATBOT, CLOSE_CALLS, labeled_answers, model_run
from quality.evals.judges import load, rows
from quality.evals.labeled import load_labeled
from quality.services.measured import load_measured

pytestmark = pytest.mark.skipif(not CHATBOT.exists(), reason="this part runs without the others")


def test_the_labels_are_the_chatbots() -> None:
    items = load_labeled()
    assert items == labeled_answers()
    assert (len(items), sum(one.backed for one in items)) == (40, 29)
    assert {one.id for one in items if one.close_call} == CLOSE_CALLS


def test_the_models_numbers_are_the_chatbots() -> None:
    models = load_measured().models
    assert models is not None
    assert models == model_run(models.split)


def test_the_judges_numbers_come_from_the_saved_verdicts() -> None:
    judges = load_measured().judges
    assert judges is not None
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
