"""The bigger check of the judge: what it asks, and the mistakes it makes on purpose."""

import re
from collections import Counter
from dataclasses import replace

import pytest

from quality.evals.bring import CHATBOT
from quality.evals.changed import KINDS, change
from quality.evals.judge_check import (
    EACH,
    SECOND_LOOK,
    Look,
    Verdict,
    items,
    known,
    load,
    said_no,
    second_look,
    summary,
)
from quality.services.measured import load_measured

needs_chatbot = pytest.mark.skipif(not CHATBOT.exists(), reason="this part runs without the others")


@pytest.mark.parametrize(
    ("kind", "answer", "source", "wrong"),
    [
        ("a number", "Within 30 days [1].", "30 days", "Within 61 days [1]."),
        ("a number", "Within 30 days [1].", "14 days", None),
        ("a price", "It costs $3 [1].", "costs $3", "It costs $23 [1]."),
        ("yes or no", "No, it isn't [1].", "", "Yes, it isn't [1]."),
        ("yes or no", "Nothing fits.", "", None),
        ("a unit of time", "Within 30 days [1].", "30 days", "Within 30 months [1]."),
        ("a unit of time", "30 days, or 60 days", "30 days, 60 days", "30 months, or 60 days"),
        ("a unit of time", "30 დღის განმავლობაში", "30 დღე", "30 თვის განმავლობაში"),
        ("a day or month", "Closed on Monday.", "Closed on Monday.", "Closed on Thursday."),
        ("a day or month", "31 იანვრამდე", "31 იანვრამდე", "31 ოქტომბრამდე"),
    ],
)
def test_one_fact_is_changed(kind: str, answer: str, source: str, wrong: str | None) -> None:
    assert KINDS[kind](answer, source) == wrong


@needs_chatbot
def test_every_kind_and_group_has_its_share_and_no_answer_is_used_twice() -> None:
    made = [one for one in items() if one.changed]
    assert set(Counter((one.changed, one.group) for one in made).values()) == {EACH}
    assert len({one.id.split(",")[0] for one in made}) == len(made)
    assert made == [one for one in items() if one.changed]
    assert change([], EACH) == []


@needs_chatbot
def test_a_changed_answer_keeps_its_source_marks() -> None:
    real = {one.id: one for one in items() if not one.changed}
    for one in items():
        if one.changed:
            before = real[one.id.split(",")[0]].answer
            assert one.answer != before
            assert re.findall(r"\[\d+\]", one.answer) == re.findall(r"\[\d+\]", before)


@needs_chatbot
def test_the_numbers_shown_are_the_saved_verdicts() -> None:
    """Stale? cd quality && uv run python -m quality.evals.judge_check."""
    wanted = items()
    found = known(wanted, load())
    assert len(found) == len(wanted)
    assert load_measured().judge == summary(found)


def verdict(*, backed: bool, said: bool | None, of: str = "a") -> Verdict:
    return Verdict(
        id=of, asked="", group="en", backed=backed, said=said, dollars=0, date="2026-12-22"
    )


def test_a_reply_without_a_verdict_counts_against_the_judge() -> None:
    assert said_no([verdict(backed=True, said=None)]).hits == 1
    assert said_no([verdict(backed=False, said=None)]).hits == 0


@needs_chatbot
def test_the_second_look_is_counted_beside_the_grades() -> None:
    looks = [Look.model_validate_json(one) for one in SECOND_LOOK.read_text("utf-8").splitlines()]
    assert len({one.answer for one in looks}) == len(looks) == 110
    rows = list(second_look(known(items(), load()), looks))[2:]
    assert rows == [
        "| not backed | no | 9 | 0 | 9 | 0 |",
        "| not backed | yes | 11 | 3 | 5 | 3 |",
        "| backed | no | 45 | 22 | 0 | 23 |",
        "| backed | yes | 45 | 43 | 0 | 2 |",
    ]


@needs_chatbot
def test_a_corrected_grade_counts_without_asking_again() -> None:
    real = next(one for one in items() if not one.changed and not one.backed)
    saved = {real.id: load()[real.id]}
    [now] = known([replace(real, backed=True)], saved)
    assert now.backed
