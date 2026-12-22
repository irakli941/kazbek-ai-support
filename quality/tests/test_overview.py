"""What the dashboard counts."""

from collections.abc import Iterator
from contextlib import closing

import pytest

from quality.core.catalog import GEMMA, GLM, NO_TOKENS, Tokens
from quality.core.routes import RouteName
from quality.services.overview import ENOUGH, look_back
from quality.services.traces import Asked, Ending, Kind, Outcome, Traces, Try

AT = 1_800_000_000.0


@pytest.fixture
def traces() -> Iterator[Traces]:
    with closing(Traces(":memory:")) as made:
        yield made


def asked(
    traces: Traces, name: str, ending: Ending, *, chat: str = "c1", route: RouteName = "chatbot"
) -> None:
    traces.begin(Asked(name, AT, chat, route, "answer", "en"))
    traces.end(name, ending)


def saw(
    traces: Traces, name: str, *, backed: bool | None, chat: str = "c1", judge: str = "J"
) -> None:
    kind: Kind = "answer"
    traces.add_outcome(Outcome(name, AT + 1, chat, "chatbot", "en", kind))
    traces.judged(name, backed=backed, judge=judge if backed is not None else None, reason="")


def done(seconds: float = 1, *, model: str = GEMMA, dollars: float = 0.001) -> Ending:
    return Ending("done", seconds, model, GEMMA, "", Tokens(100, 10), dollars)


def test_a_conversation_adds_up_its_requests(traces: Traces) -> None:
    asked(traces, "1", done())
    asked(traces, "2", done(2, model=GLM))
    saw(traces, "a", backed=True)
    saw(traces, "b", backed=False)
    seen = look_back(traces, AT + 9, 0)
    [chat] = seen.conversations
    assert (chat.requests, chat.tokens, chat.dollars, chat.seconds) == (2, 220, 0.002, 3)
    assert chat.models == ["Gemma 4 26B", "GLM 4.7 Flash"]
    assert (chat.judged, chat.backed, chat.fell_back) == (2, 1, True)


def test_the_judges_cost_is_kept_apart(traces: Traces) -> None:
    asked(traces, "1", done())
    asked(traces, "2", done(dollars=0.5), route="judge")
    asked(traces, "3", done(dollars=0.25), route="second-judge")
    seen = look_back(traces, AT + 9, 0)
    assert (seen.dollars, seen.judging_dollars) == (0.001, 0.75)
    assert [one.route for one in seen.routes] == ["chatbot"]
    assert seen.conversations[0].requests == 1


def test_verdicts_of_two_judges_are_never_mixed(traces: Traces) -> None:
    saw(traces, "a", backed=False, judge="old")
    saw(traces, "b", backed=True, judge="new")
    seen = look_back(traces, AT + 9, 0)
    assert (seen.judge, seen.judged, seen.backed) == ("new", 1, 1)


@pytest.mark.parametrize(("requests", "known"), [(ENOUGH - 1, False), (ENOUGH, True)])
def test_no_p95_from_a_handful(traces: Traces, requests: int, *, known: bool) -> None:
    for n in range(requests):
        asked(traces, str(n), done(n))
    [route] = look_back(traces, AT + 9, 0).routes
    assert (route.p95 is not None) is known
    assert route.p50 is not None


def test_a_kept_reply_is_neither_paid_nor_a_fallback(traces: Traces) -> None:
    asked(traces, "1", Ending("done", 0.01, GLM, GEMMA, "exact", NO_TOKENS, 0, 0.002))
    seen = look_back(traces, AT + 9, 0)
    assert (seen.cache.exact, seen.cache.saved, seen.dollars) == (1, 0.002, 0)
    assert seen.routes[0].fell_back == 0


def test_every_failed_try_is_on_the_list(traces: Traces) -> None:
    asked(traces, "1", done(model=GLM))
    traces.tried(Try("1", GEMMA, ok=False, reason="overloaded", seconds=1), aside=0, used=0)
    traces.tried(Try("1", GLM, ok=True, reason="", seconds=1), aside=0, used=0)
    [one] = look_back(traces, AT + 9, 0).fallbacks
    assert (one.wanted, one.model, one.reason) == ("Gemma 4 26B", "GLM 4.7 Flash", "overloaded")


def test_older_than_the_period_is_not_counted(traces: Traces) -> None:
    asked(traces, "1", done())
    assert look_back(traces, AT + 9, AT + 5).conversation_count == 0
