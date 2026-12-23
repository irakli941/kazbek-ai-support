"""One message of the customer, from the moment it arrives to the reply."""

import json
from collections.abc import AsyncGenerator, Awaitable, Callable, Mapping, Sequence
from contextlib import AbstractAsyncContextManager, asynccontextmanager
from dataclasses import dataclass, field
from pathlib import Path

from mcp import StdioServerParameters
from mcp.server import MCPServer
from pydantic import JsonValue, TypeAdapter

from agent.core.facts import NOT_SENT, unfounded
from agent.core.instructions import Wording, agent_instructions
from agent.core.privacy import Marks, without_cards
from agent.core.shop import Customer
from agent.core.wording import language_of, no_person, over_limit
from agent.services.chat_models import Message, Model, ModelError, ToolCall, asked_by
from agent.services.conversations import (
    Conversation,
    Waiting,
    everything_said,
    save,
    say,
    start_turn,
)
from agent.services.database import Database, write_log
from agent.services.files import ShopFiles
from agent.services.gateway import Gateway
from agent.services.loop import (
    MADE_UP,
    Brain,
    Done,
    Limits,
    Note,
    OverLimit,
    Spent,
    run_loop,
    tool_message,
)
from agent.services.research import WithLibrary, WithResearch
from agent.services.toolbox import Question, Result, Toolbox, Tools, open_toolbox, server_command

_CALLS = TypeAdapter(list[ToolCall])
_BUSY = "still answering the last message"
_SAID_NO = (
    "The customer pressed no, so nothing was changed. Say that it stays as it is. "
    "Don't ask them to confirm again."
)
_UNSURE = "This stopped half-way. Look at the order to see whether it happened."
_WROTE = "The customer wrote a new message instead of confirming. Nothing was changed."


type Event = tuple[str, str, JsonValue]


class BusyError(Exception):
    """A message is still being answered, or there is nothing to confirm."""


@dataclass(frozen=True, slots=True)
class Agent:
    models: Sequence[Model]
    shop: ShopFiles
    store_dir: Path
    gateway: Gateway | None = None
    faults: str = ""
    wording: Wording = "detailed"
    sub_agent: bool = True
    limits: Limits = field(default_factory=Limits)
    server: Callable[[str, Mapping[str, str]], StdioServerParameters | MCPServer] = server_command

    def marks_of(self, talk: Conversation) -> Marks:
        return Marks(talk.marks, _known(self.shop.customers[talk.customer]))

    # These three save what the customer did at once, and give back the work still to do. A page can
    # answer the customer first and let the work run on.

    def hear(self, database: Database, talk: Conversation, text: str) -> Awaitable[Spent]:
        if talk.state == "working":
            raise BusyError(_BUSY)
        if talk.waiting:
            happened = _UNSURE if talk.waiting.agreed else _WROTE
            talk.messages.append(tool_message(talk.waiting.call_id, happened))
            talk.waiting = None
        marks = self.marks_of(talk)
        hidden = marks.hide(text)
        talk.lang = language_of(text, talk.lang)
        news = [
            f"(The shop told the customer: {marks.hide(told)})" for told in _news(database, talk)
        ]
        talk.messages.append({"role": "user", "content": "\n".join([*news, hidden])})
        talk.marks = marks.values
        event: Event = ("customer", "wrote", {"text": hidden})
        return self._start(database, talk, event, shown=without_cards(text))

    def confirm(self, database: Database, talk: Conversation, *, agree: bool) -> Awaitable[Spent]:
        waiting = talk.waiting
        if waiting is None or talk.state == "working":
            message = "there is nothing to confirm"
            raise BusyError(message)
        what = "confirmed" if agree else "declined"
        if agree:
            talk.waiting = waiting.model_copy(update={"agreed": True})
        else:
            talk.messages.append(tool_message(waiting.call_id, _SAID_NO))
            talk.waiting = None
        return self._start(database, talk, ("customer", what, {"asked": waiting.question}))

    def again(self, database: Database, talk: Conversation) -> Awaitable[Spent]:
        if talk.state != "failed":
            message = "there is nothing to repeat"
            raise BusyError(message)
        return self._start(database, talk, ("customer", "tried again", {}))

    def _start(
        self, database: Database, talk: Conversation, event: Event, shown: str = ""
    ) -> Awaitable[Spent]:
        marks = self.marks_of(talk)

        def note(who: str, what: str, detail: JsonValue) -> None:
            with database.change() as db:
                write_log(db, talk.id, who, what, marks.hide_in(detail))

        # Saved before anything can go wrong, all of it or nothing, so no message is ever lost.
        who, what, detail = event
        with database.change() as db:
            if not start_turn(db, talk):
                raise BusyError(_BUSY)
            if shown:
                say(db, talk.id, "customer", shown)
            write_log(db, talk.id, who, what, marks.hide_in(detail))
        return self._think(database, talk, marks, note)

    async def _think(
        self, database: Database, talk: Conversation, marks: Marks, note: Note
    ) -> Spent:
        models = [asked_by(model, talk.id, talk.lang) for model in self.models]
        brain = Brain(models, talk.id, note)
        answer: str | None = None
        try:
            answer = await self._work(database, talk, brain, marks)
            talk.state = "ready"
        except ModelError as error:
            talk.state = "failed"
            note("system", "message failed", {"why": str(error)})
        except BaseException as error:
            talk.state = "failed"
            note("system", "message failed", {"why": type(error).__name__})
            raise
        finally:
            talk.marks = marks.values
            talk.model = brain.spent.models[-1] if brain.spent.models else talk.model
            with database.change() as db:
                save(db, talk)
        if self.gateway and (answer is not None or talk.state == "failed"):
            await self.gateway.tell(talk, answer or "")
        return brain.spent

    async def _work(
        self, database: Database, talk: Conversation, brain: Brain, marks: Marks
    ) -> str | None:
        """The model's answer, for the judges. Empty when the customer got our own words at a
        limit, and None when nothing was said yet."""
        system: Message = {
            "role": "system",
            "content": agent_instructions(
                self.wording, self.shop.orders.today, sub_agent=self.sub_agent
            ),
        }
        failure: ModelError | None = None
        answer: str | None = None
        async with self._tools(database, talk, brain, marks) as tools:
            try:
                if talk.waiting and talk.waiting.agreed:
                    await _do_confirmed(talk, talk.waiting, tools, brain)
                if talk.waiting:  # for the customer's yes, not for us
                    return None
                messages = [system, *talk.messages]
                end = await _founded(brain, messages, tools, self.limits)
            except ModelError as error:
                talk.messages = _whole(messages[1:])
                failure = error
            else:
                talk.messages = messages[1:]
                shown = await _finish(talk, end, tools, brain)
                if shown:
                    with database.change() as db:
                        say(db, talk.id, "agent", marks.show(shown))
                    answer = shown if isinstance(end, Done) else ""
        if failure:  # raised out here, or the tool servers would wrap it in groups of their own
            raise failure
        return answer

    @asynccontextmanager
    async def _tools(
        self, database: Database, talk: Conversation, brain: Brain, marks: Marks
    ) -> AsyncGenerator[Tools]:
        environment = {
            "AGENT_STORE_DIR": str(self.store_dir),
            "AGENT_DATABASE": str(database.path),
            "AGENT_CUSTOMER": talk.customer,
            "AGENT_CONVERSATION": talk.id,
            "AGENT_LANG": talk.lang,
            "AGENT_FAULTS": self.faults,
        }

        def library() -> AbstractAsyncContextManager[Toolbox]:
            return open_toolbox(self.server("agent.tools.library", environment), marks)

        async with open_toolbox(self.server("agent.tools.orders", environment), marks) as desk:
            if self.sub_agent:
                yield WithResearch(desk, library, brain, self.shop.orders.today)
            else:
                async with library() as shelf:
                    yield WithLibrary(desk, shelf)


def _known(customer: Customer) -> list[tuple[str, str]]:
    names = [customer.name.en, customer.name.ka]
    street = customer.address.street
    return [
        ("email", customer.email),
        ("phone", customer.phone),
        *(("street", part) for part in {street, street.partition(",")[0]}),
        *(("name", part) for name in names for part in (name, *name.split())),
    ]


def _news(database: Database, talk: Conversation) -> list[str]:
    """What the support desk said since the customer last wrote. The model has not seen it yet."""
    news: list[str] = []
    for line in everything_said(database, talk.id):
        news = (
            [*news, line["text"]]
            if line["who"] == "shop"
            else []
            if line["who"] == "customer"
            else news
        )
    return news


def _whole(messages: list[Message]) -> list[Message]:
    """Drops a tool call that never got its answer. No model accepts a talk with one in it."""
    answered = {message.get("tool_call_id") for message in messages}
    for place, message in enumerate(messages):
        calls = message.get("tool_calls")
        if isinstance(calls, list) and any(
            isinstance(call, dict) and call["id"] not in answered for call in calls
        ):
            return messages[:place]
    return messages


async def _founded(
    brain: Brain, messages: list[Message], tools: Tools, limits: Limits
) -> Done | Waiting | OverLimit:
    """Holds back a reply with an order or amount nobody gave. The model gets one more try, and
    then a person answers. What was made up is kept in the log only: in the conversation it would
    count next time as something that was said."""
    end = await run_loop(brain, messages, tools, limits)
    made_up = _made_up(messages, tools, end)
    if not made_up:
        return end
    _hold_back(brain, messages, end, made_up)
    correction: Message = {"role": "user", "content": NOT_SENT.format(facts=", ".join(made_up))}
    messages.append(correction)
    try:
        end = await run_loop(brain, messages, tools, limits)
    finally:
        messages.remove(correction)
    made_up = _made_up(messages, tools, end)
    if not made_up:
        return end
    _hold_back(brain, messages, end, made_up)
    return OverLimit(MADE_UP)


def _made_up(
    messages: Sequence[Message], tools: Tools, end: Done | Waiting | OverLimit
) -> list[str]:
    if not isinstance(end, Done):
        return []

    def said_by(*roles: str) -> list[str]:
        return [str(message.get("content")) for message in messages if message["role"] in roles]

    # After the customer's no, the tool's answer names no order: the question to it does. An
    # amount there proves nothing, because the model wrote it.
    asked = [
        call.function.arguments
        for message in messages
        for call in _CALLS.validate_python(message.get("tool_calls") or [])
    ]
    return unfounded(
        end.text,
        shop=[*said_by("system", "tool"), json.dumps(tools.specs, ensure_ascii=False)],
        customer=said_by("user"),
        orders=asked,
    )


def _hold_back(
    brain: Brain, messages: list[Message], end: Done | Waiting | OverLimit, made_up: list[str]
) -> None:
    messages.pop()
    text = end.text if isinstance(end, Done) else ""
    brain.note("system", "reply held back", {"text": text, "made_up": [*made_up]})


def _has_ticket(messages: Sequence[Message]) -> bool:
    """Whether a person was already called since the customer last wrote."""
    for message in reversed(messages):
        if message["role"] == "user":
            return False
        if message["role"] == "tool" and '"ticket"' in str(message.get("content")):
            return True
    return False


async def _do_confirmed(talk: Conversation, waiting: Waiting, tools: Tools, brain: Brain) -> None:
    result = await tools.call(waiting.name, waiting.arguments, waiting.key, agreed=waiting.question)
    if isinstance(result, Question):  # the facts changed since: ask about the new ones
        brain.note("agent", f"asks again before {waiting.name}", {"asks": result.text})
        talk.waiting = waiting.model_copy(update={"question": result.text, "agreed": False})
        return
    detail: dict[str, JsonValue] = {
        "result": result.text,
        "failed": result.is_error,
        "broke": result.broke,
    }
    brain.note("agent", f"used {waiting.name}", detail)
    talk.messages.append(tool_message(waiting.call_id, result.text))
    talk.waiting = None


async def _finish(
    talk: Conversation, end: Done | Waiting | OverLimit, tools: Tools, brain: Brain
) -> str:
    match end:
        case Done(text):
            brain.note("agent", "answered", {"text": text})
            return text
        case Waiting():
            talk.waiting = end
            return ""
        case OverLimit(limit):
            brain.note("system", "limit reached", {"limit": limit})
            if _has_ticket(talk.messages):
                text = over_limit(talk.lang)
                talk.messages.append({"role": "assistant", "content": text})
                return text
            summary = "The assistant reached its limit. Please read the conversation."
            ticket = await tools.call(
                "ask_a_person", {"topic": "other", "summary": summary}, f"{talk.id}/{talk.turn}"
            )
            opened = isinstance(ticket, Result) and not ticket.is_error
            if not opened:
                brain.note("system", "no ticket opened", {"why": ticket.text})
            text = over_limit(talk.lang) if opened else no_person(talk.lang)
            talk.messages.append({"role": "assistant", "content": text})
            return text
