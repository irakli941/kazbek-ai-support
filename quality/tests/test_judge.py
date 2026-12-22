"""Two judges read what a person saw, and one "no" is enough."""

import asyncio

import httpx2
import pytest

from quality.core.catalog import GLM, GPT_OSS
from quality.core.judging import PROMPTS, VerdictError
from quality.services.judge import Judge, Seen
from quality.services.traces import Outcome
from tests.fakes import SAID, Providers, gateway, reply

YES, NO = reply('{"backed": true}'), reply('Well: {"backed": false}')
SEEN = Seen(
    id="a1",
    conversation="c1",
    route="chatbot",
    lang="en",
    kind="answer",
    answer=SAID,
    sources=["Boots"],
)


def hear(providers: Providers, *seen: Seen, share: float = 1) -> list[Outcome]:
    built = gateway(providers)
    judge = Judge(built, built.traces, share, pauses=(0, 0))

    async def run() -> None:
        for one in seen:
            judge.hear(one)
        await asyncio.gather(*judge._running)  # noqa: SLF001 - else nobody knows when it is done

    asyncio.run(run())
    return list(built.traces.outcomes(0))


def test_backed_needs_two_judges(providers: Providers) -> None:
    providers.says = {GLM: [YES], GPT_OSS: [YES]}
    [outcome] = hear(providers, SEEN)
    assert (outcome.state, outcome.backed) == ("judged", True)
    assert providers.asked == [GLM, GPT_OSS]


@pytest.mark.parametrize(("first", "second", "asked"), [(NO, YES, 1), (YES, NO, 2)])
def test_one_no_is_enough(
    providers: Providers, first: httpx2.Response, second: httpx2.Response, asked: int
) -> None:
    providers.says = {GLM: [first], GPT_OSS: [second]}
    [outcome] = hear(providers, SEEN)
    assert outcome.backed is False
    assert len(providers.asked) == asked


def test_a_judge_that_is_down_is_asked_again(providers: Providers) -> None:
    providers.says = {GLM: [httpx2.Response(400), YES], GPT_OSS: [YES]}
    [outcome] = hear(providers, SEEN)
    assert outcome.backed is True


def test_no_verdict_is_not_a_good_verdict(providers: Providers) -> None:
    providers.says = {GLM: [reply("I like it")]}
    [outcome] = hear(providers, SEEN)
    assert (outcome.state, outcome.backed) == ("not judged", None)
    assert outcome.reason == "the judge gave no verdict"


@pytest.mark.parametrize(
    "seen",
    [
        SEEN.model_copy(update={"kind": "unknown"}),
        SEEN.model_copy(update={"kind": "failed", "answer": ""}),
        SEEN.model_copy(update={"sources": []}),
    ],
)
def test_nothing_to_judge_costs_nothing(providers: Providers, seen: Seen) -> None:
    [outcome] = hear(providers, seen)
    assert outcome.state == "nothing to judge"
    assert providers.asked == []


def test_an_answer_told_twice_is_judged_once(providers: Providers) -> None:
    providers.says = {GLM: [YES], GPT_OSS: [YES]}
    assert len(hear(providers, SEEN, SEEN)) == 1
    assert len(providers.asked) == 2


def test_a_smaller_share_judges_fewer(providers: Providers) -> None:
    hear(providers, SEEN, share=0)
    assert providers.asked == []


@pytest.mark.parametrize("said", ["", "yes", '{"backed": "maybe"}', '{"unsupported": "x"}'])
def test_what_is_not_a_verdict_is_an_error(said: str) -> None:
    for prompt in PROMPTS.values():
        with pytest.raises(VerdictError):
            prompt.read(said)
