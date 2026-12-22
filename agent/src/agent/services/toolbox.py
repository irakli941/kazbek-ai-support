"""The model's side of MCP: starts a tool server, lists its tools and calls them, with retries.
Personal data turns from marks into the real thing here, and back."""

import asyncio
import sys
from collections.abc import AsyncGenerator, Mapping, Sequence
from contextlib import asynccontextmanager
from dataclasses import dataclass, field, replace
from typing import Protocol, cast

from mcp import Client, MCPError, StdioServerParameters
from mcp.client import ClientRequestContext
from mcp.server import MCPServer
from mcp.types import (
    CallToolResult,
    ElicitRequestFormParams,
    ElicitRequestParams,
    ElicitResult,
    RequestParamsMeta,
    TextContent,
)
from pydantic import JsonValue

from agent.core.privacy import Marks

KEY = "agent/key"
_PAUSES = (0.2, 1.0)  # seconds before the second and the third try
_CALL_SECONDS = 5


@dataclass(frozen=True, slots=True)
class Result:
    text: str
    is_error: bool = False
    broke: bool = False  # the tool itself failed, not just said no


@dataclass(frozen=True, slots=True)
class Question:
    """The tool wants the customer's yes to exactly this text. Nothing has changed yet."""

    text: str


class Tools(Protocol):
    @property
    def specs(self) -> Sequence[JsonValue]: ...

    async def call(
        self, name: str, arguments: Mapping[str, JsonValue], key: str, agreed: str | None = None
    ) -> Result | Question: ...


@dataclass(slots=True)
class _Asked:
    """Between one call and the server's question about it."""

    agreed: str | None = None
    question: str | None = None

    def start(self, agreed: str | None) -> None:
        self.agreed, self.question = agreed, None

    async def answer(
        self, context: ClientRequestContext, params: ElicitRequestParams
    ) -> ElicitResult:
        del context
        if isinstance(params, ElicitRequestFormParams) and params.message == self.agreed:
            return ElicitResult(action="accept", content={"agree": True})
        self.question = params.message
        return ElicitResult(action="cancel")


@dataclass(frozen=True, slots=True)
class Toolbox:
    client: Client
    specs: Sequence[JsonValue]
    asked: _Asked = field(repr=False)
    marks: Marks = field(repr=False)

    async def call(
        self, name: str, arguments: Mapping[str, JsonValue], key: str, agreed: str | None = None
    ) -> Result | Question:
        result = await self._once(name, arguments, key, agreed)
        for pause in _PAUSES:
            if isinstance(result, Question) or not result.broke:
                break
            await asyncio.sleep(pause)
            result = await self._once(name, arguments, key, agreed)
        return result

    async def _once(
        self, name: str, arguments: Mapping[str, JsonValue], key: str, agreed: str | None
    ) -> Result | Question:
        self.asked.start(agreed)
        real = {name: self.marks.show_in(value) for name, value in arguments.items()}
        try:
            result = await self.client.call_tool(
                name,
                real,
                read_timeout_seconds=_CALL_SECONDS,
                meta=cast("RequestParamsMeta", {KEY: key}),
            )
        except MCPError:
            return _broken(name)
        if self.asked.question is not None:
            return Question(self.asked.question)
        answer = _read(name, result)
        return replace(answer, text=self.marks.hide(answer.text))


def _broken(name: str) -> Result:
    text = f"{name} is not working right now. Its answer is unknown."
    return Result(text, is_error=True, broke=True)


def _read(name: str, result: CallToolResult) -> Result:
    text = "\n".join(block.text for block in result.content if isinstance(block, TextContent))
    prefix = f"Error executing tool {name}"
    if result.is_error and text == prefix:  # a crash: the server keeps the reason in its own log
        return _broken(name)
    return Result(text.removeprefix(f"{prefix}: "), is_error=bool(result.is_error))


def server_command(module: str, environment: Mapping[str, str]) -> StdioServerParameters:
    # The server gets these variables and nothing else: above all not the model's key.
    return StdioServerParameters(command=sys.executable, args=["-m", module], env=dict(environment))


@asynccontextmanager
async def open_toolbox(
    server: StdioServerParameters | MCPServer, marks: Marks
) -> AsyncGenerator[Toolbox]:
    asked = _Asked()
    async with Client(server, elicitation_callback=asked.answer) as client:
        tools = (await client.list_tools()).tools
        specs: list[JsonValue] = [
            {
                "type": "function",
                "function": {
                    "name": tool.name,
                    "description": tool.description or "",
                    "parameters": tool.input_schema,
                },
            }
            for tool in tools
        ]
        yield Toolbox(client, specs, asked, marks)
