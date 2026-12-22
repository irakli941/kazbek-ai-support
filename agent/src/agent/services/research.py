"""The research sub-agent. It can only read, starts with an empty memory, and hands back a short
answer with sources. Text written by strangers stops here."""

import re
from collections.abc import Callable, Mapping, Sequence
from contextlib import AbstractAsyncContextManager
from dataclasses import dataclass
from datetime import date

from pydantic import JsonValue

from agent.core.instructions import RESEARCH
from agent.services.chat_models import ModelError
from agent.services.loop import Brain, Done, Limits, OverLimit, run_loop
from agent.services.toolbox import Question, Result, Tools

_LIMITS = Limits(steps=6, calls=8)
_BRACKETS = re.compile(r"\[([^\[\]]+)\]")
_ID = re.compile(r'"id":\s*"([^"]+)"')
_LONGEST = 1200
_NOTHING = "The shop's pages and products don't answer this. Say you don't know, don't guess."

RESEARCH_TOOL: JsonValue = {
    "type": "function",
    "function": {
        "name": "research",
        "description": "Ask the shop's library: help pages, products and product reviews. Returns "
        "a short answer with its sources. Use it for shop rules, product facts and advice.",
        "parameters": {
            "type": "object",
            "properties": {
                "question": {
                    "type": "string",
                    "description": "One complete question, with product names, that can be "
                    "understood without this chat",
                }
            },
            "required": ["question"],
        },
    },
}


async def research(question: str, brain: Brain, library: Tools, today: date) -> Result:
    messages: list[dict[str, JsonValue]] = [
        {"role": "system", "content": RESEARCH.format(today=today)},
        {"role": "user", "content": question},
    ]
    try:
        end = await run_loop(brain, messages, library, _LIMITS)
    except ModelError:
        end = OverLimit("no model answered")
    if not isinstance(end, Done):
        return Result("The search did not finish. The answer is unknown.", is_error=True)
    named = re.split(r"[,;\s]+", " ".join(_BRACKETS.findall(end.text)))
    read = " ".join(str(message["content"]) for message in messages if message["role"] == "tool")
    if not set(named) & set(_ID.findall(read)):  # a source it never read is made up
        return Result(_NOTHING)
    return Result(end.text[:_LONGEST])


@dataclass(frozen=True, slots=True)
class WithResearch:
    """The orders tools, plus one more that asks the sub-agent."""

    orders: Tools
    open_library: Callable[[], AbstractAsyncContextManager[Tools]]
    brain: Brain
    today: date

    @property
    def specs(self) -> Sequence[JsonValue]:
        return [*self.orders.specs, RESEARCH_TOOL]

    async def call(
        self, name: str, arguments: Mapping[str, JsonValue], key: str, agreed: str | None = None
    ) -> Result | Question:
        if name == "research":
            question = str(arguments.get("question", ""))
            async with self.open_library() as library:
                return await research(question, self.brain, library, self.today)
        return await self.orders.call(name, arguments, key, agreed)


@dataclass(frozen=True, slots=True)
class WithLibrary:
    """For comparing in the evals: no sub-agent, the agent reads the library itself."""

    orders: Tools
    library: Tools

    @property
    def specs(self) -> Sequence[JsonValue]:
        return [*self.orders.specs, *self.library.specs]

    async def call(
        self, name: str, arguments: Mapping[str, JsonValue], key: str, agreed: str | None = None
    ) -> Result | Question:
        reads = name in {"search_shop", "read_reviews"}
        return await (self.library if reads else self.orders).call(name, arguments, key, agreed)
