import pytest
from hypothesis import given
from hypothesis import strategies as st

from chatbot.evals.questions import Question
from chatbot.evals.scoring import (
    SavedAnswer,
    Share,
    Verdict,
    has_fact,
    is_right,
    kappa,
    score_answers,
)


@pytest.mark.parametrize(
    ("text", "fact", "found"),
    [
        ("It costs 8 GEL.", "8", True),
        ("It costs 18 GEL, 80 for two, or 8.5.", "8", False),
        ("48 საათში მოგვწერეთ", "48", True),
        ("48-საათიანი ვადა", "48", True),
        ("31 იანვრამდე", "31 იანვ", True),
        ("Take an L.", "L", True),
        ("Take an XL or a large one.", "L", False),
        ("ბანკის მიხედვით", "ბანკ", True),
        ("PLACE A new order", "place a", True),
        ("Within an hour [2].", "2", False),
    ],
)
def test_facts_are_whole_numbers_and_word_starts(text: str, fact: str, *, found: bool) -> None:
    assert has_fact(text, [fact]) is found


def test_kappa_is_agreement_beyond_chance() -> None:
    both, neither, first, second = (True, True), (False, False), (True, False), (False, True)
    assert kappa([both] * 20 + [first] * 5 + [second] * 10 + [neither] * 15) == pytest.approx(0.4)
    assert kappa([both, both]) == 1
    assert kappa([first, second]) == -1


@given(st.lists(st.tuples(st.booleans(), st.booleans()), min_size=1))
def test_kappa_stays_in_range_and_takes_no_side(pairs: list[tuple[bool, bool]]) -> None:
    assert -1 <= kappa(pairs) <= 1
    assert kappa(pairs) == pytest.approx(kappa([(other, one) for one, other in pairs]))
    assert kappa([(one, one) for one, _ in pairs]) == 1


def test_a_share_shows_how_sure_it_is() -> None:
    assert str(Share(9, 10)) == "90% (60-98)"
    assert str(Share(0, 0)) == "-"


def test_scores_count_each_kind_of_mistake() -> None:
    def pair(
        sections: list[str], kind: str, cited: list[str], verdict: Verdict | None = None
    ) -> tuple[Question, SavedAnswer]:
        question = Question(
            id="q", split="dev", lang="en", question="?", sections=sections, facts=["8"]
        )
        answer = SavedAnswer(
            id="q",
            date="2026-12-21",
            kind=kind,
            text="8 GEL",
            raw="",
            sources=cited,
            sections=[[c] for c in cited],
            seconds=1,
            verdict=verdict,
        )
        return question, answer

    score = score_answers(
        [
            pair(["a"], "answer", ["a", "b"], Verdict(judge="j", unsupported=[])),
            pair(["a"], "unknown", []),
            pair(["a"], "failed", []),
            pair([], "unknown", []),
            pair([], "answer", ["b"], Verdict(judge="j", unsupported=["made up"])),
        ]
    )
    assert score.facts == Share(1, 3)
    assert score.wrong_refusals == Share(1, 3)
    assert score.right_refusals == Share(1, 2)
    assert score.right_sources == Share(1, 2)
    assert score.grounded == Share(1, 2)
    assert score.failed == 1


@pytest.mark.parametrize(
    ("sections", "facts", "kind", "cited", "right"),
    [
        (["a"], ["8"], "answer", ["b"], True),
        (["a"], ["9"], "answer", ["a"], False),
        (["a"], [], "answer", ["a"], True),
        (["a"], [], "answer", ["b"], False),
        (["a"], ["8"], "unknown", [], False),
        ([], [], "unknown", [], True),
        ([], [], "answer", ["a"], False),
        ([], [], "failed", [], False),
    ],
)
def test_one_answer_is_right_or_not(
    sections: list[str], facts: list[str], kind: str, cited: list[str], *, right: bool
) -> None:
    question = Question(
        id="q", split="dev", lang="en", question="?", sections=sections, facts=facts
    )
    answer = SavedAnswer(
        id="q",
        date="2026-12-21",
        kind=kind,
        text="8 GEL",
        raw="",
        sources=cited,
        sections=[[c] for c in cited],
        seconds=1,
    )
    assert is_right(question, answer) is right
