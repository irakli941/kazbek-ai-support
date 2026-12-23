"""Think, use tools, think again, until there is an answer, a question for the customer or a limit.
The agent and its research sub-agent both run on this."""

import json
import time
from collections import Counter
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field

from pydantic import JsonValue, TypeAdapter, ValidationError

from agent.services.chat_models import Message, Model, ModelError, Reply, ToolCall
from agent.services.conversations import Waiting
from agent.services.toolbox import Question, Tools

type Note = Callable[[str, str, JsonValue], None]  # who, what, detail: one line in the log

MADE_UP = "made-up facts"  # a limit too: the second such reply in one message
_ARGUMENTS = TypeAdapter(dict[str, JsonValue])


@dataclass(frozen=True, slots=True)
class Limits:
    steps: int = 8
    calls: int = 12
    same_call: int = 2
    whole_message: int = 20  # model calls, the sub-agent's included


@dataclass(slots=True)
class Spent:
    steps: int = 0
    calls: int = 0
    prompt_tokens: int = 0
    completion_tokens: int = 0
    model_seconds: float = 0
    models: list[str] = field(default_factory=list)

    def add(self, reply: Reply) -> None:
        self.steps += 1
        self.prompt_tokens += reply.prompt_tokens
        self.completion_tokens += reply.completion_tokens
        self.model_seconds += reply.seconds
        if reply.model not in self.models:
            self.models.append(reply.model)


@dataclass(frozen=True, slots=True)
class Done:
    text: str


@dataclass(frozen=True, slots=True)
class OverLimit:
    limit: str


@dataclass(slots=True)
class Brain:
    """The models of one turn. Once one fails, the next one finishes the turn, because a
    conversation that jumps back and forth is harder to follow and to measure."""

    models: Sequence[Model]
    conversation: str
    note: Note
    spent: Spent = field(default_factory=Spent)
    started: float = field(default_factory=time.monotonic)

    async def reply(self, messages: Sequence[Message], tools: Sequence[JsonValue]) -> Reply:
        while self.models:
            try:
                reply = await self.models[0].reply(messages, tools)
            except ModelError as error:
                self.note("system", "model failed", {"why": str(error)})
                if len(self.models) == 1:
                    raise
                self.models = self.models[1:]
                self.started = time.monotonic()
            else:
                self.spent.add(reply)
                return reply
        message = "no model is set up"
        raise ModelError(message)

    @property
    def out_of_time(self) -> bool:
        return time.monotonic() - self.started > self.models[0].turn_seconds


def tool_message(call_id: str, text: str) -> Message:
    return {"role": "tool", "tool_call_id": call_id, "content": text}


async def run_loop(
    brain: Brain, messages: list[Message], tools: Tools, limits: Limits
) -> Done | Waiting | OverLimit:
    seen: Counter[str] = Counter()
    calls = 0
    for _ in range(limits.steps):
        if brain.out_of_time:
            return OverLimit("time")
        if brain.spent.steps >= limits.whole_message:
            return OverLimit("model calls")
        reply = await brain.reply(messages, tools.specs)
        messages.append(reply.message)
        if not reply.calls:
            return Done(reply.text)
        ask: Waiting | None = None
        for call in reply.calls:
            calls += 1
            brain.spent.calls += 1
            if calls > limits.calls:
                messages.append(tool_message(call.id, "Not run: too many tool calls."))
            elif ask:
                messages.append(tool_message(call.id, "Not run: the customer must confirm first."))
            else:
                ask = await _run_call(brain, messages, tools, call, seen, limits)
        if ask:
            return ask
        if calls > limits.calls:
            return OverLimit("tool calls")
    return OverLimit("steps")


async def _run_call(  # noqa: PLR0913, PLR0917 - the loop's own state, used only by it
    brain: Brain,
    messages: list[Message],
    tools: Tools,
    call: ToolCall,
    seen: Counter[str],
    limits: Limits,
) -> Waiting | None:
    name = call.function.name
    try:
        arguments = _ARGUMENTS.validate_json(call.function.arguments or "{}")
    except ValidationError:
        messages.append(tool_message(call.id, "The arguments were not a JSON object."))
        return None
    same = f"{name} {json.dumps(arguments, sort_keys=True)}"
    seen[same] += 1
    if seen[same] > limits.same_call:
        text = "Not run: you already made this call and have its answer. Use it or stop."
        messages.append(tool_message(call.id, text))
        brain.note("system", "repeated call refused", {"tool": name})
        return None
    # Some models number their calls from one in every reply, so the key has the place too.
    key = f"{brain.conversation}/{len(messages)}/{call.id}"
    result = await tools.call(name, arguments, key)
    if isinstance(result, Question):
        brain.note("agent", f"wants to use {name}", {"arguments": arguments, "asks": result.text})
        return Waiting(
            call_id=call.id, key=key, name=name, arguments=arguments, question=result.text
        )
    detail: JsonValue = {
        "arguments": arguments,
        "result": result.text,
        "failed": result.is_error,
        "broke": result.broke,
    }
    brain.note("agent", f"used {name}", detail)
    messages.append(tool_message(call.id, result.text))
    return None
