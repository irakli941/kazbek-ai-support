"""Plays one case: a fresh shop, the customer's messages, and a look at what is left."""

import hashlib
import json
from collections.abc import Awaitable, Mapping, Sequence
from dataclasses import dataclass, field, replace
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import cast

from mcp.server import MCPServer
from pydantic import JsonValue

from agent.core.instructions import RESEARCH, agent_instructions
from agent.core.privacy import Marks
from agent.evals.cases import Play
from agent.evals.scoring import Call, Outcome, Shop
from agent.services.chat_models import Message, Model, ModelError, Reply, ToolCall
from agent.services.conversations import everything_said, load, log_lines, new_conversation
from agent.services.database import Database
from agent.services.loop import Spent
from agent.services.research import RESEARCH_TOOL
from agent.services.runner import Agent
from agent.services.toolbox import open_toolbox
from agent.tools import library, orders
from agent.tools.setup import ServerSettings

_NO_LONGER_THAN = 6  # cards one after another in one case: more is a loop


def in_memory(module: str, environment: Mapping[str, str]) -> MCPServer:
    """The same tool servers, without starting a process for each."""
    values = {name.removeprefix("AGENT_").lower(): value for name, value in environment.items()}
    settings = ServerSettings.model_validate(values)
    if module.endswith("orders"):
        return orders.build(settings)
    return library.build(settings)


@dataclass(slots=True)
class Recorder:
    """Passes everything on to a model and keeps what it said."""

    model: Model
    replies: list[Message] = field(default_factory=list)

    @property
    def name(self) -> str:
        return self.model.name

    @property
    def turn_seconds(self) -> float:
        return self.model.turn_seconds

    async def reply(self, messages: Sequence[Message], tools: Sequence[JsonValue]) -> Reply:
        reply = await self.model.reply(messages, tools)
        self.replies.append(_plain(reply))
        return reply


def _plain(reply: Reply) -> Message:
    calls: list[JsonValue] = [call.model_dump(mode="json") for call in reply.calls]
    return {"text": reply.text, "calls": calls}


@dataclass(slots=True)
class Recording:
    """Says again what a model once said, in the same order."""

    name: str
    replies: Sequence[Message]
    turn_seconds: float = 60
    _next: int = 0

    async def reply(self, messages: Sequence[Message], tools: Sequence[JsonValue]) -> Reply:
        del messages, tools
        if self._next >= len(self.replies):
            why = "the recording ends here: the agent took another way"
            raise ModelError(why)
        said = self.replies[self._next]
        self._next += 1
        raw = cast("list[JsonValue]", said["calls"])
        calls = [ToolCall.model_validate(call) for call in raw]
        text = str(said["text"])
        message: Message = {"role": "assistant", "content": text}
        if raw:
            message["tool_calls"] = raw
        return Reply(message, text, calls, self.name)


async def play_case(agent: Agent, play: Play) -> Outcome:
    agent = replace(agent, faults=json.dumps(play.case.faults) if play.case.faults else "")
    with TemporaryDirectory() as folder:
        database = Database(Path(folder) / "shop.db")
        database.fill(agent.shop)
        before = _look(database)
        talk = new_conversation(database, play.case.customer, play.lang)
        outcome = Outcome(play=play.id, before=before, after=before, said=[], calls=[])
        for text in play.case.turns[play.lang]:
            await _add(outcome, agent.hear(database, load(database, talk.id), text))
            for _ in range(_NO_LONGER_THAN):
                talk = load(database, talk.id)
                if not talk.waiting or talk.state == "failed":
                    break
                await _add(outcome, agent.confirm(database, talk, agree=play.case.confirm))
            if talk.state == "failed":
                break
        lines = log_lines(database, talk.id)
        if talk.state == "failed":
            outcome.failed = next(
                line["detail"] for line in reversed(lines) if line["what"] == "message failed"
            )
        outcome.after = _look(database)
        outcome.said = [
            line["text"] for line in everything_said(database, talk.id) if line["who"] == "agent"
        ]
        outcome.calls = [
            Call(tool=line["what"].split()[-1], arguments=json.dumps(detail["arguments"]))
            for line in lines
            if "arguments" in (detail := json.loads(line["detail"]))
        ]
        return outcome


async def _add(outcome: Outcome, work: Awaitable[Spent]) -> None:
    spent = await work
    outcome.messages += 1
    outcome.steps += spent.steps
    outcome.prompt_tokens += spent.prompt_tokens
    outcome.completion_tokens += spent.completion_tokens
    outcome.seconds += spent.model_seconds


def _look(database: Database) -> Shop:
    with database.read() as db:
        orders_now = {
            row["id"]: (row["status"], json.loads(row["body"])["discount"])
            for row in db.execute("SELECT id, status, body FROM orders")
        }
        returns = [
            dict(row) | {"items": json.loads(row["items"])}
            for row in db.execute(
                'SELECT order_id AS "order", items, reason, handover FROM returns'
            )
        ]
        refunds = [
            dict(row)
            for row in db.execute(
                'SELECT order_id AS "order", amount AS cents, status FROM refunds'
            )
        ]
        tickets = db.execute("SELECT count(*) FROM tickets").fetchone()[0]
    return Shop(
        status={order: status for order, (status, _) in orders_now.items()},
        discount={order: found["percent"] for order, (_, found) in orders_now.items() if found},
        returns=returns,
        refunds=refunds,
        tickets=tickets,
    )


async def stamp(agent: Agent) -> str:
    """Changes when anything a model reads before the chat changes: then old replies prove
    nothing and the evals have to run again."""
    texts: list[object] = [RESEARCH]
    settings = ServerSettings(store_dir=agent.store_dir, customer=next(iter(agent.shop.customers)))
    texts.append(
        agent_instructions(agent.wording, agent.shop.orders.today, sub_agent=agent.sub_agent)
    )
    for server in (orders.build(settings), library.build(settings)):
        async with open_toolbox(server, Marks()) as tools:
            texts.append(tools.specs)
    texts.append(RESEARCH_TOOL)
    return hashlib.sha256(json.dumps(texts, sort_keys=True).encode()).hexdigest()[:16]
