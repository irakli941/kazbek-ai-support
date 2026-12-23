import asyncio
import json
from contextlib import closing
from pathlib import Path

import httpx2
import pytest
from hypothesis import given
from hypothesis import settings as hypothesis_settings
from hypothesis import strategies as st
from pydantic import ValidationError

from quality.core.catalog import GEMINI_31, GEMINI_35, GEMMA, GLM, MODELS, Tokens
from quality.core.routes import ROUTES, Limit, problems_for_demo
from quality.services.gateway import Ask, Gateway, NoAnswerError
from quality.services.traces import Asked, Traces, Try
from tests.fakes import SAID, Providers, ask, gateway, reply, settings

DAY_OVER = httpx2.Response(429, text="Quota exceeded: GenerateRequestsPerDayPerProjectPerModel")
FIRST, SECOND = ROUTES["chatbot"].demo[:2]
NOON = 1_800_000_000 - 1_800_000_000 % 86_400 + 43_200.0


def say(built: Gateway, asked: Ask) -> str:
    return asyncio.run(built.answer(asked)).text


def test_first_model_answers_and_the_trace_has_its_price(providers: Providers) -> None:
    built = gateway(providers)
    assert say(built, ask()) == "Yes. [1]"
    [request] = built.traces.requests(0)
    assert (request.state, request.model, request.fell_back) == ("done", GEMMA, False)
    assert request.dollars == pytest.approx((100 * 0.10 + 10 * 0.30) / 1e6)


def test_the_kind_of_question_picks_the_order(providers: Providers) -> None:
    built = gateway(providers)
    say(built, ask(lang="latin"))
    say(built, ask(route="agent"))
    assert providers.asked == [GEMINI_35, GEMINI_35]


@pytest.mark.parametrize(
    ("said", "reason"),
    [
        (httpx2.Response(503), "overloaded (HTTP 503)"),
        (httpx2.Response(400, text=SAID), "refused the request (HTTP 400)"),
        (httpx2.ReadTimeout(""), "no answer in 12 seconds"),
        (reply(""), "an empty reply"),
        (DAY_OVER, "free allowance for today used up"),
    ],
)
def test_the_next_model_takes_over_and_the_reason_is_kept(
    providers: Providers, said: httpx2.Response | Exception, reason: str
) -> None:
    providers.says[GEMMA] = [said]
    built = gateway(providers)
    say(built, ask())
    [request] = built.traces.requests(0)
    assert (request.wanted, request.model, request.fell_back) == (GEMMA, GEMINI_35, True)
    assert [(one.ok, one.reason) for one in built.traces.tries(0)] == [(False, reason), (True, "")]


def test_for_a_measurement_one_model_answers_and_none_takes_over(providers: Providers) -> None:
    providers.says[GLM] = [reply(), DAY_OVER]
    built = gateway(providers, only_model=GLM)
    assert say(built, ask(route="agent")) == "Yes. [1]"
    with pytest.raises(NoAnswerError):
        say(built, ask(lang="latin"))
    assert providers.asked == [GLM, GLM]
    with pytest.raises(ValidationError, match="ONLY_MODEL"):
        settings(only_model="no-such-model")


def test_a_cut_off_reply_is_paid_for_too(providers: Providers) -> None:
    cut = {"choices": [{"message": {"content": "Yes, y"}, "finish_reason": "length"}]}
    usage = {"prompt_tokens": 1000, "completion_tokens": 100}
    providers.says[GEMMA] = [httpx2.Response(200, json={**cut, "usage": usage})]
    built = gateway(providers)
    say(built, ask())
    [request] = built.traces.requests(0)
    assert (request.tokens.read, request.tokens.wrote) == (1100, 110)
    second = MODELS[GEMINI_35].dollars(Tokens(100, 10))
    assert request.dollars == pytest.approx(MODELS[GEMMA].dollars(Tokens(1000, 100)) + second)


def test_a_used_up_model_rests_until_its_day_starts_and_its_siblings_with_it(
    providers: Providers,
) -> None:
    clock = [NOON]
    providers.says[FIRST] = [DAY_OVER, reply()]
    built = gateway(providers, clock, public_demo=True, gateway_key="own")
    with pytest.raises(NoAnswerError) as error:  # the next is on the same Cloudflare account
        say(built, ask())
    assert error.value.retry_after > 60
    assert providers.asked == [FIRST]
    clock[0] += 86_401
    assert say(built, ask()) == "Yes. [1]"


def test_a_model_rests_as_long_as_its_whole_allowance(providers: Providers) -> None:
    providers.says = {
        FIRST: [httpx2.Response(429, headers={"retry-after": "9"})],
        SECOND: [DAY_OVER],
    }
    built = gateway(providers, [NOON], public_demo=True, gateway_key="own")
    for _ in range(2):
        with pytest.raises(NoAnswerError) as error:
            say(built, ask())
    assert error.value.retry_after >= 60


def test_a_reply_that_was_stopped_is_not_an_answer(providers: Providers) -> None:
    """The chatbot refuses it, so keeping it would fail the same question for a day."""
    message = {"role": "assistant", "content": "Yes [1], but"}
    stopped = {"choices": [{"message": message, "finish_reason": "content_filter"}]}
    providers.says[GEMMA] = [httpx2.Response(200, json=stopped)]
    built = gateway(providers)
    assert say(built, ask()) == "Yes. [1]"
    assert providers.asked == [GEMMA, GEMINI_35]


def test_a_busy_model_rests_only_a_moment(providers: Providers) -> None:
    clock = [NOON]
    providers.says[GEMMA] = [httpx2.Response(429, headers={"retry-after": "9999"}), reply()]
    built = gateway(providers, clock)
    say(built, ask("one"))
    say(built, ask("two"))
    clock[0] += 61
    say(built, ask("three"))
    assert providers.asked == [GEMMA, GEMINI_35, GEMINI_35, GEMMA]


def test_all_models_down_is_an_error_not_an_answer(providers: Providers) -> None:
    providers.says = {name: [httpx2.Response(500)] for name in (GEMMA, GEMINI_35, GLM)}
    built = gateway(providers)
    with pytest.raises(NoAnswerError, match="no model answered"):
        say(built, ask())
    [request] = built.traces.requests(0)
    assert (request.state, request.model) == ("failed", None)


def test_the_demo_never_asks_google(providers: Providers) -> None:
    assert problems_for_demo() == []
    built = gateway(providers, public_demo=True, gateway_key="own")
    for route in ROUTES:
        for lang in ("en", "ka", "latin"):
            assert not {GEMINI_35, GEMINI_31} & set(built.order(route, lang))
    with pytest.raises(ValidationError, match="GATEWAY_KEY"):
        settings(public_demo=True)


def test_a_name_others_can_open_needs_a_key_of_its_own() -> None:
    with pytest.raises(ValidationError, match="GATEWAY_KEY"):
        settings(hosts=["localhost", "demo.example"])
    assert settings(hosts=["demo.example"], gateway_key="own").hosts == ["demo.example"]


# The cache


def test_the_same_request_again_asks_no_model(providers: Providers) -> None:
    built = gateway(providers)
    say(built, ask(conversation="c1"))
    assert say(built, ask(conversation="c2")) == "Yes. [1]"
    assert providers.asked == [GEMMA]
    assert asyncio.run(built.answer(ask())).body["kept"] is True
    first, second, _ = built.traces.requests(0)
    assert (second.cache, second.dollars, second.saved) == ("exact", 0, first.dollars)


def test_an_agents_answer_is_never_reused(providers: Providers) -> None:
    built = gateway(providers)
    say(built, ask(route="agent"))
    say(built, ask(route="agent"))
    assert len(providers.asked) == 2


def test_a_stand_ins_answer_is_not_kept(providers: Providers) -> None:
    providers.says[GEMMA] = [httpx2.Response(400), reply("Better. [1]")]
    built = gateway(providers)
    say(built, ask())
    assert say(built, ask()) == "Better. [1]"


def _near(providers: Providers, first: Ask, second: Ask) -> bool:
    built = gateway(providers)
    say(built, first)
    say(built, second)
    return built.traces.requests(0)[1].cache == "near"


def test_a_question_worded_differently_gets_the_same_reply(providers: Providers) -> None:
    providers.same = True
    assert _near(providers, ask("Can I send it back?"), ask("May I return it?"))
    assert providers.asked == [GEMMA]
    assert providers.compared == [{"first": "May I return it?", "second": "Can I send it back?"}]


def test_a_shared_reply_says_which_question_it_was_written_for(providers: Providers) -> None:
    """The part checks the reply against that question too: its asker may have dictated a part."""
    providers.same = True
    built = gateway(providers)
    first = asyncio.run(built.answer(ask("May I return it?")))
    again = asyncio.run(built.answer(ask("May I return it?")))
    shared = asyncio.run(built.answer(ask("Can I send it back?")))
    assert [one.body.get("asked_first") for one in (first, again, shared)] == [
        None,
        None,
        "May I return it?",
    ]


@pytest.mark.parametrize(
    "second",
    [
        ask("May I return it after 30 days?", sources=["tents", "boots"]),  # another best page
        ask("May I return it after 30 days?", sources=["maps", "tents"]),  # the cited one is gone
        ask("May I return it after 30 days?", sources=[]),
        ask("Can I send it back after 60 days?"),
    ],
)
def test_some_questions_are_not_even_compared(providers: Providers, second: Ask) -> None:
    providers.same = True
    assert not _near(providers, ask("Can I send it back after 30 days?"), second)
    assert not providers.compared


def test_the_sources_of_a_shared_reply_are_found_again(providers: Providers) -> None:
    providers.same = True
    providers.says[GEMMA] = [reply("Yes [1]. In 30 days [3] [1].")]
    built = gateway(providers)
    say(built, ask("one", sources=["boots", "tents", "returns"]))
    assert say(built, ask("two", sources=["boots", "returns", "maps"])) == (
        "Yes [1]. In 30 days [2] [1]."
    )


@pytest.mark.parametrize(
    "said", ["NOT_IN_PAGES", "Yes.", "Yes. [7]", "Yes. [0]", "Yes [1]. No [1, 2]."]
)
def test_a_reply_whose_sources_cant_be_moved_is_not_shared(providers: Providers, said: str) -> None:
    providers.same = True
    providers.says[GEMMA] = [reply(said)]
    assert not _near(providers, ask("one"), ask("two"))


@pytest.mark.parametrize("same", [False, httpx2.ReadTimeout("")])
def test_without_a_yes_the_question_is_answered_anew(
    providers: Providers, *, same: bool | Exception
) -> None:
    providers.same = same
    built = gateway(providers)
    say(built, ask("one"))
    assert say(built, ask("two")) == "Yes. [1]"
    assert providers.asked == [GEMMA, GEMMA]
    assert built.traces.requests(0)[1].fell_back is False


def test_comparing_is_paid_for_too(providers: Providers) -> None:
    providers.same = True
    assert _near(providers, ask("one"), ask("two"))
    first, second = providers.opened[0].requests(0)
    assert (second.tokens.read, second.tokens.wrote) == (50, 1)
    assert 0 < second.dollars < second.saved == first.dollars


# The limits


def test_over_the_limit_no_model_is_asked(providers: Providers) -> None:
    clock = [NOON]
    built = gateway(providers, clock, limits={"chatbot": (1, 10**9)})
    say(built, ask("one"))
    with pytest.raises(NoAnswerError) as error:
        say(built, ask("two"))
    assert (error.value.limit, error.value.retry_after) == (True, 43_200)
    assert say(built, ask("one")) == "Yes. [1]"  # the cache costs nothing
    clock[0] += 43_201
    say(built, ask("two"))
    assert [one.state for one in built.traces.requests(0)] == ["done", "refused", "done", "done"]


@hypothesis_settings(max_examples=200)
@given(
    limit=st.builds(Limit, st.integers(0, 6), st.integers(0, 40)),
    steps=st.lists(
        st.tuples(st.integers(0, 7), st.integers(1, 15), st.floats(0, 1), st.booleans()),
        max_size=40,
    ),
)
def test_no_order_of_requests_passes_a_limit(
    limit: Limit, steps: list[tuple[int, int, float, bool]]
) -> None:
    """Requests overlap: some set tokens aside while others are still waiting for their reply. A
    try is let through exactly when it fits, whatever happened before."""
    with closing(Traces(":memory:")) as traces:
        _overlap(traces, limit, steps)


def _overlap(traces: Traces, limit: Limit, steps: list[tuple[int, int, float, bool]]) -> None:
    started: set[int] = set()
    let: set[int] = set()
    waiting: dict[int, tuple[int, int]] = {}
    used = 0
    for number, most, share, finish in steps:
        asked = Asked(str(number), NOON, "c", "chatbot", "answer", "en")
        if number not in started:
            traces.begin(asked)
        if number in waiting and finish:
            aside, really = waiting.pop(number)
            traces.tried(
                Try(asked.id, GEMMA, ok=True, reason="", seconds=0), aside=aside, used=really
            )
            used += really
        elif number not in waiting:
            aside = sum(most for most, _ in waiting.values())
            fits = used + aside + most <= limit.tokens and len(let - {number}) < limit.requests
            assert traces.set_aside(asked, most, limit) is fits
            if fits:
                let.add(number)
                waiting[number] = (most, int(most * share))
        started.add(number)


# Nothing of what was said is kept


def test_no_words_of_a_chat_reach_the_disk(providers: Providers, tmp_path: Path) -> None:
    providers.says[GEMMA] = [httpx2.Response(400, text=SAID), reply("Secret reply [1]")]
    built = gateway(providers)
    built.traces.close()
    built.traces = Traces(tmp_path / "traces.db")
    say(built, ask(conversation="visit-7"))
    say(built, ask(conversation="visit-7"))
    built.traces.close()
    saved = b"".join(path.read_bytes() for path in tmp_path.iterdir())
    for words in (SAID, "Secret reply", "Passages", "visit-7"):
        assert words.encode() not in saved


def test_a_program_that_stopped_leaves_nothing_open(tmp_path: Path) -> None:
    with closing(Traces(tmp_path / "traces.db")) as traces:
        traces.begin(Asked("1", NOON, "c", "chatbot", "answer", "en"))
    with closing(Traces(tmp_path / "traces.db")) as again:
        again.tidy(NOON)
        assert [one.state for one in again.requests(0)] == ["failed"]
        again.tidy(NOON + 91 * 86_400)
        assert again.requests(0) == []


# A chat that moves between providers


def test_extra_fields_fit_the_provider_that_is_asked(providers: Providers) -> None:
    built = gateway(providers)
    signed = {"id": "1", "function": {}, "extra_content": {"google": {"thought_signature": "x"}}}
    plain = {"id": "2", "function": {}}
    messages = [
        {"role": "user", "content": "hi"},
        {"role": "assistant", "tool_calls": [signed]},
        {"role": "assistant", "tool_calls": [plain]},
    ]
    providers.says[GEMINI_35] = providers.says[GEMINI_31] = [httpx2.Response(500)]
    body = ask(route="agent").model_copy(update={"messages": messages})
    say(built, body)
    google, _, cloudflare = (json.dumps(one) for one in providers.bodies)
    assert '"thought_signature": "x"' in google
    assert "skip_thought_signature_validator" in google
    assert "extra_content" not in cloudflare


def test_every_call_to_cloudflare_goes_through_the_spending_stop(providers: Providers) -> None:
    providers.says[GEMMA] = [httpx2.Response(500)]
    say(gateway(providers, cloudflare_gateway="ours"), ask())
    assert providers.asked[:2] == [GEMMA, GEMINI_35]
    assert providers.gateways[:2] == ["ours", None]


def test_an_account_without_a_gateway_is_not_asked_for_one(providers: Providers) -> None:
    """Cloudflare refuses the call when the account has no gateway of that name."""
    say(gateway(providers), ask())
    assert (providers.asked[0], providers.gateways[0]) == (GEMMA, None)


def test_a_model_that_thinks_has_its_room_set_aside(providers: Providers) -> None:
    built = gateway(providers, limits={"chatbot": (9, 5_000)}, public_demo=True, gateway_key="own")
    with pytest.raises(NoAnswerError) as error:  # it may write 5,500, whatever the request says
        say(built, ask(max_tokens=100))
    assert error.value.limit
    assert providers.asked == []


def test_the_spending_stop_rests_cloudflare_until_its_day_starts(providers: Providers) -> None:
    stopped = httpx2.Response(
        429, json={"success": False, "error": {"message": "Spending limit exceeded"}}
    )
    providers.says[FIRST] = [stopped]
    built = gateway(providers, [NOON], public_demo=True, gateway_key="own")
    with pytest.raises(NoAnswerError) as error:
        say(built, ask())
    assert error.value.retry_after > 60
    assert providers.asked == [FIRST]


def test_empty_fields_of_another_model_are_left_out(providers: Providers) -> None:
    """Gemini refuses the whole chat for one `function_call: null`, so it could never come back."""
    built = gateway(providers)
    hello = {"role": "assistant", "content": "hello"}
    call: dict[str, object] = {
        "role": "assistant",
        "content": None,
        "tool_calls": [{"extra_content": {}}],
    }
    messages = [{**hello, "refusal": None, "function_call": None}, call]
    say(built, ask(route="agent").model_copy(update={"messages": messages}))
    [sent] = providers.bodies
    assert sent["messages"] == [hello, call]


def test_glm_is_the_last_resort(providers: Providers) -> None:
    for lang in ("ka", "latin"):
        assert gateway(providers).order("chatbot", lang)[-1] == GLM
