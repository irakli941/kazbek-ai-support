import json
from typing import TYPE_CHECKING

import pytest
from hypothesis import given
from hypothesis import strategies as st

from agent.core.privacy import GONE, Marks, without_cards

if TYPE_CHECKING:
    from pydantic import JsonValue


@pytest.mark.parametrize(
    ("text", "hidden"),
    [
        ("mail nino@post.example please", "mail [email_1] please"),
        ("ჩემი ნომერია 555 01 00 11", "ჩემი ნომერია [phone_1]"),
        ("+995 555 01 00 11", "[phone_1]"),
        ("GE29NB0000000101904917", "[bank_account_1]"),
        ("GE29 NB00 0000 0101 9049 17", "[bank_account_1]"),
        ("my card 4242 4242 4242 4242", "my card [card_1]"),
        ("ID 01001012345", "ID [id_number_1]"),
        ("I am Nino Beridze", "I am [name_1]"),
        ("order NO-1001 of 2026-12-21, 1,290 GEL", "order NO-1001 of 2026-12-21, 1,290 GEL"),
        ("2026-12-21 2026-12-23", "2026-12-21 2026-12-23"),
        ("NO-1001 21.12.2026 15:30", "NO-1001 21.12.2026 15:30"),
        ("2026-12-22 599 12 34 56", "2026-12-22 [phone_1]"),
        ("599123456ზე", "[phone_1]ზე"),
        ("(599) 12-34-56 or 599.12.34.57", "([phone_1] or [phone_2]"),
        ("tel-599123456", "tel-[phone_1]"),
        ("GE29NB0000000101904917ზე", "[bank_account_1]ზე"),
        ("4111 1111 1111 1111 12/27", "[card_1]/27"),
        ("4111111111111111ით", "[card_1]ით"),
        ("I'm Nino, at 12 Nisli Street flat 7", "I'm [name_1], at [street_1]"),
        ("12 nisli street", "[street_1]"),
        ("Ninotsminda", "Ninotsminda"),
    ],
)
def test_personal_data_becomes_marks(text: str, hidden: str) -> None:
    names = [("name", "Nino Beridze"), ("name", "Beridze"), ("name", "Nino")]
    streets = [("street", "12 Nisli Street, flat 7"), ("street", "12 Nisli Street")]
    marks = Marks(known=names + streets)
    assert marks.hide(text) == hidden


def test_the_same_value_keeps_its_mark_and_comes_back() -> None:
    marks = Marks()
    text = "write to a@b.example or c@d.example, better a@b.example"
    hidden = marks.hide(text)
    assert hidden == "write to [email_1] or [email_2], better [email_1]"
    assert Marks(marks.values).show(hidden) == text


def test_a_card_number_never_comes_back() -> None:
    marks = Marks()
    assert marks.show(marks.hide("4242424242424242")) == GONE
    assert "4242" not in json.dumps(marks.values)


def test_a_card_number_is_not_kept_with_the_message() -> None:
    text = "card 4242 4242 4242 4242 12/27, phone 599 12 34 56, order NO-1001 of 2026-12-21"
    kept = f"card {GONE}/27, phone 599 12 34 56, order NO-1001 of 2026-12-21"
    assert without_cards(text) == kept


def test_numbers_without_quotes_are_hidden_too() -> None:
    marks = Marks()
    value: JsonValue = {"phone": 555010011, "items": [{"quantity": 2, "ok": True}]}
    hidden = {"phone": "[phone_1]", "items": [{"quantity": 2, "ok": True}]}
    assert marks.hide_in(value) == hidden


words = st.text("abcdefghijklmnopqrstuvwxyzაბგდევზ .,!?", max_size=40)
phones = st.from_regex(r"5[0-9]{8}", fullmatch=True)
emails = st.from_regex(r"[a-z]{1,10}@[a-z]{1,10}\.example", fullmatch=True)


@given(words, st.one_of(phones, emails), words)
def test_whatever_is_around_it_the_value_is_gone_and_can_come_back(
    before: str, value: str, after: str
) -> None:
    marks = Marks()
    text = f"{before} {value} {after}"
    hidden = marks.hide(text)
    assert value not in hidden
    assert marks.show(hidden) == text
