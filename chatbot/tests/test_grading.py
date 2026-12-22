"""The grader sees no model name, and what it graded is never asked of it again."""

from chatbot.evals.grading import Graded, sheet, sheet_id, table
from chatbot.evals.questions import Question
from chatbot.evals.scoring import SavedAnswer

QUESTIONS = {
    "returns.en": Question(
        id="returns.en",
        split="test",
        lang="en",
        question="How many days do I have to send something back?",
        sections=["returns#window"],
        facts=["30"],
    ),
    "weather.ka": Question(
        id="weather.ka", split="test", lang="ka", question="ამინდი?", sections=[], facts=[]
    ),
}
TEXTS = {"en/returns#window": "Returns: 30 days.", "en/shipping#cost": "Shipping: 5 GEL."}


def saved(question: str, kind: str, text: str, sources: list[str]) -> SavedAnswer:
    return SavedAnswer(
        id=question,
        date="2026-12-22",
        kind=kind,
        text=text,
        raw=text,
        sources=sources,
        sections=[[source.split("/", 1)[1]] for source in sources],
        seconds=1.0,
    )


ANSWERS = {
    "model-a": [
        saved("returns.en", "answer", "You have 30 days [1].", ["en/returns#window"]),
        saved("weather.ka", "unknown", "არ ვიცი.", []),
    ],
    "model-b": [saved("returns.en", "answer", "Shipping is 5 GEL [1].", ["en/shipping#cost"])],
}


def grade(model: str, question: str, grade: str, *, backed: bool = True) -> Graded:
    answer = next(one for one in ANSWERS[model] if one.id == question)
    return Graded.model_validate(
        {
            "id": sheet_id(model, answer),
            "grade": grade,
            "backed": backed,
            "same_language": True,
            "why": "",
            "grader": "a grader",
        }
    )


def test_the_sheet_hides_the_model_and_the_key_names_it() -> None:
    items, key = sheet(ANSWERS, QUESTIONS, TEXTS)
    assert not any("model-" in item.model_dump_json() for item in items)
    assert {(one.model, one.question) for one in key} == {
        ("model-a", "returns.en"),
        ("model-a", "weather.ka"),
        ("model-b", "returns.en"),
    }
    assert [item.id for item in items] == sorted(one.id for one in key)
    wrong_page = next(item for item in items if item.answer.startswith("Shipping"))
    assert wrong_page.where_the_answer_is == ["Returns: 30 days."]
    assert wrong_page.passages_the_answer_named == ["Shipping: 5 GEL."]
    assert wrong_page.expected_facts == ["30"]


def test_the_table_counts_grades_beside_the_exact_check_and_says_what_is_missing() -> None:
    grades = [
        grade("model-a", "returns.en", "right"),
        grade("model-b", "returns.en", "wrong", backed=False),
    ]
    lines = list(table(ANSWERS, QUESTIONS, {one.id: one for one in grades}))
    assert "| model-a | en | 1 | 100% (21-100) | 0% (0-79) | 0% (0-79) | 100% (21-100) " in lines[2]
    assert next(line for line in lines if line.startswith("| model-b | en")).endswith(
        "| 0% (0-79) | 100% (21-100) |"
    )
    assert lines[-1] == "model-a: 1 of 2 answers have no grade"


def test_an_answer_that_changed_needs_a_new_grade() -> None:
    old = grade("model-b", "returns.en", "wrong")
    again = {"model-b": [saved("returns.en", "answer", "30 days [1].", ["en/returns#window"])]}
    lines = list(table(again, QUESTIONS, {old.id: old}))
    assert lines[-1] == "model-b: 1 of 1 answers have no grade"
