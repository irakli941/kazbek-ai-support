"""The agent behind the quality part's gateway: what it sends, and what it does when it's off."""

import json
from dataclasses import dataclass, field, replace

import httpx2
import pytest
from pydantic import JsonValue, SecretStr

from agent.evals.playing import in_memory
from agent.services.conversations import everything_said, load, new_conversation
from agent.services.database import Database
from agent.services.files import ShopFiles
from agent.services.gateway import Gateway
from agent.services.loop import Limits
from agent.services.runner import Agent
from agent.services.settings import Settings
from tests.conftest import STORE
from tests.fakes import Reply, says, uses

pytestmark = pytest.mark.anyio

TRACK: Reply = uses(("track_parcel", {"order_id": "NO-1003"}))


@dataclass
class Program:
    """A gateway that writes down what it got, and says each reply once."""

    replies: list[Reply]
    outcomes_work: bool = True
    asked: list[dict[str, JsonValue]] = field(default_factory=list)
    outcomes: list[dict[str, JsonValue]] = field(default_factory=list)

    def _answer(self, request: httpx2.Request) -> httpx2.Response:
        assert request.headers["authorization"] == "Bearer k"
        body = json.loads(request.content)
        if request.url.path == "/v1/outcomes":
            self.outcomes.append(body)
            return httpx2.Response(202 if self.outcomes_work else 500)
        self.asked.append(body)
        if not self.replies:
            return httpx2.Response(503)
        choices: JsonValue = [{"message": dict(self.replies.pop(0))}]
        return httpx2.Response(200, json={"model": "Gemma 4 26B", "choices": choices})

    def agent(self, shop: ShopFiles) -> Agent:
        gateway = Gateway("http://gateway", SecretStr("k"), httpx2.MockTransport(self._answer))
        return Agent([gateway.model()], shop, STORE, gateway, server=in_memory)


async def test_each_request_says_who_asks_and_the_end_says_what_was_seen(
    shop: ShopFiles, database: Database
) -> None:
    program = Program([TRACK, says("It is on its way, Nino.")])
    talk = new_conversation(database, "C-101", "en")
    spent = await program.agent(shop).hear(database, talk, "Where is my parcel NO-1003?")
    assert spent.models == ["Gemma 4 26B"]
    assert [(one["model"], one["metadata"]) for one in program.asked] == [
        ("agent", {"conversation": talk.id, "lang": "en"})
    ] * 2
    [seen] = program.outcomes
    assert (seen["id"], seen["kind"]) == (f"{talk.id}.1", "answer")
    assert seen["answer"] == "It is on its way, Nino."
    assert "sent" in str(seen["sources"])


async def test_personal_data_stays_here(shop: ShopFiles, database: Database) -> None:
    program = Program([says("I have [phone_1].")])
    talk = new_conversation(database, "C-101", "en")
    await program.agent(shop).hear(database, talk, "My phone is +995 555 01 00 11")
    assert "555" not in json.dumps([program.asked, program.outcomes])
    assert "555" in everything_said(database, talk.id)[-1]["text"]


async def test_a_card_to_confirm_is_not_an_answer_yet(shop: ShopFiles, database: Database) -> None:
    program = Program([uses(("cancel_order", {"order_id": "NO-1004"}))])
    talk = new_conversation(database, "C-101", "en")
    await program.agent(shop).hear(database, talk, "cancel NO-1004")
    assert not program.outcomes


async def test_our_own_words_at_the_limit_are_not_the_models_answer(
    shop: ShopFiles, database: Database
) -> None:
    """A judge would call them unbacked, and the dashboard would count a bad answer nobody wrote."""
    program = Program([TRACK, TRACK, TRACK])
    talk = new_conversation(database, "C-101", "en")
    agent = replace(program.agent(shop), limits=Limits(steps=1))
    await agent.hear(database, talk, "Where is my parcel NO-1003?")
    assert "passed it to a person" in everything_said(database, talk.id)[-1]["text"]
    assert [(one["kind"], one["answer"]) for one in program.outcomes] == [("failed", "")]


async def test_no_answer_is_told_as_a_failure(shop: ShopFiles, database: Database) -> None:
    program = Program([])
    talk = new_conversation(database, "C-101", "en")
    await program.agent(shop).hear(database, talk, "hello")
    assert [one["kind"] for one in program.outcomes] == ["failed"]


async def test_an_outcome_that_gets_lost_breaks_nothing(
    shop: ShopFiles, database: Database
) -> None:
    program = Program([says("Hello.")], outcomes_work=False)
    talk = new_conversation(database, "C-101", "en")
    await program.agent(shop).hear(database, talk, "hello")
    assert load(database, talk.id).state == "ready"


async def test_with_a_gateway_no_model_is_asked_directly() -> None:
    keys = {"gateway_url": "http://127.0.0.1:8330", "gemini_api_key": "x"}
    [model] = Settings.model_validate(keys).models()
    assert (model.name, model.base_url) == ("agent", "http://127.0.0.1:8330/v1")
