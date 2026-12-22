from hypothesis import given
from hypothesis import strategies as st

from chatbot.core.limits import DAY, HOUR, DemoLimits, network_of


def test_a_visitor_waits_until_their_oldest_question_is_an_hour_old() -> None:
    limits = DemoLimits(per_visitor_hour=2, per_day=100)
    assert limits.take("a", 0) is None
    assert limits.take("a", 60) is None
    assert limits.take("a", 120) == HOUR - 120
    assert limits.take("b", 120) is None
    assert limits.take("a", HOUR) is None


def test_the_daily_cap_is_for_everyone() -> None:
    limits = DemoLimits(per_visitor_hour=5, per_day=2)
    assert limits.take("a", 0) is None
    assert limits.take("b", 0) is None
    assert limits.take("c", 10) == DAY - 10


@given(
    st.lists(st.tuples(st.sampled_from("abc"), st.floats(0, 7200)), max_size=60),
    st.integers(1, 4),
    st.integers(1, 12),
)
def test_no_window_ever_holds_more_than_its_limit(
    asked: list[tuple[str, float]], per_visitor: int, per_day: int
) -> None:
    limits = DemoLimits(per_visitor, per_day)
    now = 0.0
    allowed: list[tuple[str, float]] = []
    for visitor, pause in asked:
        now += pause
        if limits.take(visitor, now) is None:
            allowed.append((visitor, now))
    for visitor, end in allowed:
        assert sum(end - DAY < t <= end for _, t in allowed) <= per_day
        assert sum(v == visitor and end - HOUR < t <= end for v, t in allowed) <= per_visitor


def test_one_home_is_one_visitor_however_many_addresses_it_has() -> None:
    assert network_of("2001:db8:1:2::5") == network_of("2001:db8:1:2:ffff::9")
    assert network_of("2001:db8:1:2::5") != network_of("2001:db8:1:3::5")
    assert network_of("203.0.113.9") == network_of("::ffff:203.0.113.9") == "203.0.113.9"
    assert network_of("testclient") == "testclient"
