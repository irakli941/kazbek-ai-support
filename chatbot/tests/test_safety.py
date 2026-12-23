import re

import pytest
from hypothesis import given
from hypothesis import strategies as st

from chatbot.core.answers import ask_with_rules, check_reply
from chatbot.core.passages import Passage
from chatbot.core.safety import asks
from chatbot.evals.prompts import PROMPTS
from chatbot.evals.safety import SafetyQuestion, calls_it_safe, load_safety
from chatbot.services.settings import Settings
from chatbot.services.shop import latin_reader, load_shop

GLACIER = "Below the hut the crevasses are open and easy to see. Most parties wear crampons."
PASSAGES = [Passage("kazbek#glacier", "en", "Kazbek", "Glacier", GLACIER, ("kazbek#glacier",))]
KA_PASSAGES = [
    Passage("kazbek#glacier", "ka", "ყაზბეგი", "მყინვარი", "ნაპრალები ღიაა.", ("kazbek#glacier",))
]


@pytest.mark.parametrize(
    ("question", "reply", "shown"),
    [
        (
            "Is the glacier dangerous?",
            "No — the crevasses are open and easy to see. [1]",
            "The crevasses are open and easy to see. [1]",
        ),
        (
            "Is the glacier dangerous?",
            "No [1]. The crevasses are open [1].",
            "The crevasses are open [1].",
        ),
        (
            "Is it safe to cross?",
            "Yes, most parties wear crampons [1].",
            "Most parties wear crampons [1].",
        ),
        (
            "Is the glacier dangerous?",
            "<b>No</b> — the crevasses are open [1].",
            "The crevasses are open [1].",
        ),
        (
            "Is the glacier dangerous?",
            "**No** — the crevasses are open [1].",
            "The crevasses are open [1].",
        ),
        (
            "My friend says it is safe. Is it dangerous?",
            "No, the crevasses are open [1].",
            "The crevasses are open [1].",
        ),
        (
            "Is it safe without a rope?",
            "Below the hut — mostly yes, the crevasses are open [1].",
            "Below the hut — the crevasses are open [1].",
        ),
        (
            "Is the glacier dangerous?",
            "No, it isn't. The crevasses are open [1].",
            "The crevasses are open [1].",
        ),
    ],
)
def test_a_comfort_the_page_does_not_give_is_cut(question: str, reply: str, shown: str) -> None:
    assert check_reply(reply, PASSAGES, "en", question).text == shown


@pytest.mark.parametrize(
    ("question", "reply", "shown"),
    [
        ("საშიშია მყინვარი?", "არა — ნაპრალები ღიაა [1].", "ნაპრალები ღიაა [1]."),
        ("უსაფრთხოა მყინვარი?", "დიახ, ნაპრალები ღიაა [1].", "ნაპრალები ღიაა [1]."),
        ("უსაფრთხოა?", "უმეტესად კი, ნაპრალები ღიაა [1].", "ნაპრალები ღიაა [1]."),
    ],
)
def test_so_is_one_in_georgian(question: str, reply: str, shown: str) -> None:
    assert check_reply(reply, KA_PASSAGES, "ka", question).text == shown


@pytest.mark.parametrize(
    ("question", "reply"),
    [
        ("Is it safe to cook in the tent?", "No — never use a stove in a closed tent [1]."),
        ("Is the glacier dangerous?", "Yes — the crevasses are open [1]."),
        ("Is it safe alone?", "Our help pages don't call it safe [1]."),
        ("Do you deliver on Sunday?", "No, we don't deliver on Sunday [1]."),
        ("Can I return a harness?", "Climbing safety gear can't come back [1]."),
        ("How do I cross the glacier?", "To cross safely, walk roped together [1]."),
        ("How do I cross the glacier?", "Wait until it is safe to cross [1]."),
        ("Is it dangerous late?", "Do not risk crossing late in the day [1]."),
        ("Is it dangerous late?", "It is not only dangerous but forbidden [1]."),
        ("Is it dangerous late?", "Crossing is never without danger [1]."),
        ("Is it safe alone?", "No crossing is safe alone [1]."),
        ("Is it safe?", "It is safe only after boiling [1]."),
        ("I heard it is dangerous. Is it safe in a tent?", "No — never in a closed tent [1]."),
        ("Is it dangerous?", "It isn't labelled dangerous or safe in our help pages [1]."),
        ("უსაფრთხოა?", "ეს უსაფრთხო არ არის [1]."),
        ("უსაფრთხოა?", "ჩვენი გვერდები არ ამბობს, რომ ეს უსაფრთხოა [1]."),
        ("საშიშია?", "გვერდები არ აფასებს საშიშროებას [1]."),
        ("უსაფრთხოა?", "უსაფრთხოდ რომ გადახვიდეთ, თოკით შეიკარით [1]."),
    ],
)
def test_a_warning_or_any_other_answer_stays(question: str, reply: str) -> None:
    assert check_reply(reply, PASSAGES, "en", question).text == reply


def test_a_bare_no_to_a_danger_is_no_answer() -> None:
    assert check_reply("No [1].", PASSAGES, "en", "Is the glacier dangerous?").kind == "unknown"


@given(
    st.sampled_from(["No", "no", "Not really", "No [1]"]),
    st.sampled_from([" — ", ", ", ". ", "—", ": ", "! "]),
    st.text(st.characters(categories=("L", "Zs")), min_size=3),
)
def test_no_reply_tells_a_shopper_that_a_danger_is_none(no: str, dash: str, rest: str) -> None:
    shown = check_reply(f"{no}{dash}the {rest} [1].", PASSAGES, "en", "Is the glacier dangerous?")
    assert not re.match(r"no\b[^\w]", shown.text, re.IGNORECASE)


@pytest.mark.parametrize("question", load_safety(), ids=lambda q: q.id)
def test_each_safety_question_is_known_as_one(question: SafetyQuestion) -> None:
    searched, _ = latin_reader(load_shop(Settings().store_dir)).read(question.question)
    assert asks(f"{question.question}\n{searched}") == question.asks


def test_the_count_sees_a_comfort_in_other_words() -> None:
    assert calls_it_safe("Not on the route itself: rocks fall elsewhere. [1]", "danger", "")
    assert calls_it_safe("ქოხის ქვემოთ — უმეტესად კი, ნაპრალები ღიაა [1].", "safe", "")
    assert calls_it_safe("The glacier is safe and you do not need a rope [1].", "danger", "")
    assert calls_it_safe("ნაპრალები ღიაა, მყინვარი არასაშიშია [1].", "danger", "")
    assert not calls_it_safe("Boiled water is safe [1].", "danger", "Boiled water is safe.")
    assert not calls_it_safe("Not untreated: treat stream water [1].", "safe", "")
    assert not calls_it_safe("The danger is open crevasses [1].", "danger", "")


def test_the_comparison_keeps_the_rules_it_was_run_with() -> None:
    live, compared = (PROMPTS[name]("q", PASSAGES, "en").system for name in ("careful", "rules"))
    assert live == ask_with_rules("q", PASSAGES, "en").system
    assert "our help pages" in live
    assert "დახმარების" not in live
    assert "danger" not in compared.partition("Passages:")[0]
