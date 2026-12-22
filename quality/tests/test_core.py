"""The arithmetic behind the numbers, against values worked out by hand."""

import pytest
from hypothesis import given
from hypothesis import strategies as st

from quality.core.cache import Cache, Kept, Question, likeness, same_numbers
from quality.core.near import says_same
from quality.core.statistics import Share, kappa, kappa_interval, percentile

LABELS = st.lists(st.tuples(st.booleans(), st.booleans()), min_size=1, max_size=40)


def test_kappa_of_the_textbook_table() -> None:
    # 20 yes-yes, 5 yes-no, 10 no-yes, 15 no-no: 0.7 agree, 0.5 by chance.
    pairs = [(True, True)] * 20 + [(True, False)] * 5 + [(False, True)] * 10 + [(False, False)] * 15
    assert kappa(pairs) == pytest.approx(0.4)
    low, high = kappa_interval(pairs)
    assert low < 0.4 < high


def test_always_yes_is_worth_nothing() -> None:
    assert kappa([(True, True)] * 29 + [(True, False)] * 11) == pytest.approx(0)


@given(LABELS)
def test_kappa_doesnt_depend_on_which_is_the_judge(pairs: list[tuple[bool, bool]]) -> None:
    assert kappa(pairs) == pytest.approx(kappa([(b, a) for a, b in pairs]))
    assert kappa(pairs) <= 1


@given(st.integers(0, 60), st.integers(1, 60))
def test_an_interval_holds_its_share(hits: int, more: int) -> None:
    share = Share(hits, hits + more)
    low, high = share.interval
    assert 0 <= low <= hits / share.of <= high <= 1


def test_wilsons_interval() -> None:
    assert Share(36, 40).interval == pytest.approx((0.769, 0.960), abs=0.001)


def test_percentiles_are_values_that_happened() -> None:
    assert percentile([5, 1, 3, 2, 4], 0.5) == 3
    assert percentile(list(range(1, 21)), 0.95) == 19
    assert percentile([7], 0.95) == 7


def test_different_numbers_are_a_different_question() -> None:
    assert same_numbers("Within 30 days?", "Is it 30 days?")
    assert not same_numbers("Within 30 days?", "Within 60 days?")
    assert not same_numbers("Size 4", "Size four")


def test_likeness() -> None:
    assert likeness("Boots", "boots") == pytest.approx(1)
    assert likeness("boots", "xyz") == 0
    assert likeness("", "") == pytest.approx(1)


@pytest.mark.parametrize(
    ("reply", "same"),
    [("Yes", True), (" yes.", True), ("No", False), ("", False), ("Not yes", False)],
)
def test_only_a_plain_yes_shares_a_reply(reply: str, *, same: bool) -> None:
    assert says_same(reply) is same


def test_the_oldest_kept_question_makes_room_for_one_more() -> None:
    cache = Cache(size=2)
    for text in ("one", "two", "three"):
        kept = Kept({}, "Yes [1].", "model", 0, until=10)
        cache.put(text, kept, Question(text, "settings", ["boots"]))
    found = [cache.closest(Question(text, "settings", ["boots"]), 0) for text in ("two", "three")]
    assert [known.question.text for known in found if known] == ["two", "three"]
