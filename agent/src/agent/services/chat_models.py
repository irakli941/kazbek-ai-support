"""The models that think, all behind the same OpenAI-style address (ADR 0006)."""

import json
import re
import time
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field, replace
from typing import Protocol

import httpx2
from pydantic import BaseModel, JsonValue, ValidationError

type Message = dict[str, JsonValue]

_TOO_MANY = 429
# A free allowance that only a new day brings back. Cloudflare says "daily", Google "per day".
_WHOLE_DAY = re.compile(r"per\s?day|daily", re.IGNORECASE)


class ModelError(Exception):
    """The model gave no usable reply. The message says why, for the log."""

    def __init__(self, reason: str, *, retry_after: float | None = None) -> None:
        super().__init__(reason)
        self.retry_after = retry_after  # set when waiting helps


class _Function(BaseModel):
    name: str
    arguments: str = "{}"


class ToolCall(BaseModel):
    id: str
    function: _Function


class _Message(BaseModel):
    content: str | None = None
    tool_calls: list[ToolCall] | None = None


class _Choice(BaseModel):
    message: _Message
    finish_reason: str | None = None


class _Usage(BaseModel):
    prompt_tokens: int = 0
    completion_tokens: int = 0


class _Completion(BaseModel):
    model: str = ""
    choices: list[_Choice]
    usage: _Usage = _Usage()


@dataclass(frozen=True, slots=True)
class Reply:
    message: Message
    text: str
    calls: Sequence[ToolCall]
    model: str
    prompt_tokens: int = 0
    completion_tokens: int = 0
    seconds: float = 0


def read_reply(body: bytes | str, model: str, seconds: float) -> Reply:
    try:
        completion = _Completion.model_validate_json(body)
        choice = completion.choices[0]
        # Sent back as it came: Gemini refuses the next request without its own "thought signature",
        # which sits in a field the standard doesn't know.
        raw = json.loads(body)["choices"][0]["message"]
    except (ValidationError, IndexError) as error:
        message = f"{model}: a reply that can't be read"
        raise ModelError(message) from error
    calls = choice.message.tool_calls or []
    text = (choice.message.content or "").strip()
    if choice.finish_reason == "length":
        message = f"{model}: cut off in the middle"
        raise ModelError(message)
    if not calls and not text:
        message = f"{model}: an empty reply"
        raise ModelError(message)
    usage = completion.usage
    return Reply(raw, text, calls, model, usage.prompt_tokens, usage.completion_tokens, seconds)


class Model(Protocol):
    @property
    def name(self) -> str: ...

    @property
    def turn_seconds(self) -> float:
        """How long one message of the customer may take in all."""

    async def reply(self, messages: Sequence[Message], tools: Sequence[JsonValue]) -> Reply: ...


@dataclass(frozen=True, slots=True)
class ChatModel:
    name: str
    base_url: str
    timeout: float
    turn_seconds: float
    key: str = field(default="", repr=False)
    options: Mapping[str, JsonValue] = field(default_factory=dict)
    headers: Mapping[str, str] = field(default_factory=dict)
    # Who asks, for the gateway only: it picks the model and keeps count. None for a real model.
    about: Mapping[str, JsonValue] | None = None
    transport: httpx2.AsyncBaseTransport | None = field(default=None, repr=False)

    async def reply(self, messages: Sequence[Message], tools: Sequence[JsonValue]) -> Reply:
        started = time.perf_counter()
        body = {
            "model": self.name,
            "messages": list(messages),
            "tools": list(tools),
            "temperature": 0,
            "max_tokens": 1500,
            **self.options,
            **({} if self.about is None else {"metadata": self.about}),
        }
        headers = {**self.headers, **({"Authorization": f"Bearer {self.key}"} if self.key else {})}
        try:
            async with httpx2.AsyncClient(transport=self.transport, timeout=self.timeout) as client:
                answer = await client.post(
                    f"{self.base_url}/chat/completions", json=body, headers=headers
                )
        except httpx2.HTTPError as error:
            message = f"{self.name}: {type(error).__name__}"
            raise ModelError(message, retry_after=5) from error
        if not answer.is_success and _WHOLE_DAY.search(answer.text):
            message = f"{self.name}: the free allowance for today is used up"
            raise ModelError(message, retry_after=86_400)
        if answer.status_code == _TOO_MANY or answer.is_server_error:
            message = f"{self.name}: HTTP {answer.status_code}"
            raise ModelError(message, retry_after=_wait(answer))
        if not answer.is_success:
            message = f"{self.name}: HTTP {answer.status_code} {answer.text[:300]}"
            raise ModelError(message)
        reply = read_reply(answer.content, self.name, time.perf_counter() - started)
        return reply if self.about is None else replace(reply, model=_who(answer.content))


def _who(body: bytes) -> str:
    return _Completion.model_validate_json(body).model


def asked_by(model: Model, conversation: str, lang: str) -> Model:
    if not isinstance(model, ChatModel) or model.about is None:
        return model
    return replace(model, about={"conversation": conversation, "lang": lang})


def _wait(answer: httpx2.Response) -> float:
    try:
        return max(1.0, float(answer.headers.get("retry-after", "")))
    except ValueError:
        return 15.0
