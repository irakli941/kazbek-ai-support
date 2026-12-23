"""The models that write answers, all behind the same OpenAI-style address (ADR 0006)."""

import logging
import re
import time
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field, replace
from typing import Annotated, Self

import httpx
from pydantic import BaseModel, StringConstraints, ValidationError

_WAIT_AND_ASK_AGAIN = {408, 429}
# What only a new day brings back: a free allowance (Cloudflare says "daily", Google "per day"), or
# the gateway's spending stop (docs/specs/ai-spend-stop.md).
_WHOLE_DAY = re.compile(r"per\s?day|daily|spending limit", re.IGNORECASE)
A_DAY = 86_400.0
# httpx logs every address it calls, and Cloudflare's holds the account id.
logging.getLogger("httpx").setLevel(logging.WARNING)


class ModelError(Exception):
    """The model gave no usable reply. The message says why, for the log."""

    def __init__(self, reason: str, *, retry_after: float | None = None, hung: float = 0) -> None:
        super().__init__(reason)
        self.retry_after = retry_after  # set when waiting helps
        self.hung = hung  # seconds spent on a model that never finished its answer


class BadReplyError(ModelError):
    """The model works, and has no usable reply to this one question."""

    def __init__(self, reason: str, *, prompt_tokens: int = 0, completion_tokens: int = 0) -> None:
        super().__init__(reason)
        self.prompt_tokens = prompt_tokens  # a cut-off reply is paid for too
        self.completion_tokens = completion_tokens


@dataclass(frozen=True, slots=True)
class Price:
    """What the paid plan charges, in dollars for a million tokens."""

    read: float
    written: float


# From docs/platforms/, checked on 21 and 22 Dec 2026. Cloudflare counts in neurons for a million
# tokens, and 1,000 neurons cost $0.011.
PRICES = {
    "gemini-3.5-flash-lite": Price(0.30, 2.50),
    "@cf/google/gemma-4-26b-a4b-it": Price(9_091 * 0.011 / 1_000, 27_273 * 0.011 / 1_000),
    "@cf/zai-org/glm-4.7-flash": Price(5_500 * 0.011 / 1_000, 36_400 * 0.011 / 1_000),
    "@cf/deepseek-ai/deepseek-v4.1-flash-1214": Price(0.30, 1.20),
    "@cf/openai/gpt-oss-120b": Price(0.35, 0.75),
    "@cf/qwen/qwen3.8-27b": Price(0.45, 3.20),
    "@cf/zai-org/glm-5.3": Price(1.40, 4.40),
    "@cf/thinkingmachines/inkling-2-small": Price(0.30, 1.00),
    "@cf/baai/bge-m3": Price(1_075 * 0.011 / 1_000, 0),
}
# Without this an open model thinks aloud first: ten times slower, for a one-line answer.
NO_THINKING = {"chat_template_kwargs": {"enable_thinking": False}}
# Some have their own word for the same (their model pages at Cloudflare, 22 Dec 2026). "low" is
# the least gpt-oss and Qwen offer.
OWN_WORDS = {
    "@cf/deepseek-ai/deepseek-v4.1-flash-1214": {"reasoning_effort": "none"},
    "@cf/openai/gpt-oss-120b": {"reasoning_effort": "low"},
    "@cf/thinkingmachines/inkling-2-small": {"reasoning_effort": "none"},
    "@cf/zai-org/glm-5.3": {},  # its thinking can't be turned off
}
# Thinking is written before the answer and counts as output: tokens kept free for it, on top of
# the answer's own. A guess until the first handful of questions is measured.
THINKS = {
    "@cf/zai-org/glm-5.3": 4000,
    "@cf/thinkingmachines/inkling-2-small": 4000,  # it thinks on "none" too (tried, 22 Dec 2026)
}


_HOST_GAVE_UP = {408, 504}  # the host waited for the model, as we would have


@dataclass(frozen=True, slots=True)
class Reply:
    text: str
    model: str
    prompt_tokens: int
    completion_tokens: int
    seconds: float
    dollars: float | None = None  # at list price. None when the price or the tokens are unknown
    kept: bool = False  # the gateway had it from an earlier question
    asked_first: str = ""  # that question, when it was worded differently


class _Message(BaseModel):
    # Null when a model spent everything on thinking. Empty is a failure too, not "I don't know".
    content: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class _Choice(BaseModel):
    message: _Message
    finish_reason: str | None = None


class _Usage(BaseModel):
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
    cost: float | None = None  # only the gateway says it

    @property
    def written(self) -> int:
        """Thinking is charged as writing, and some models count it only in the total."""
        return max(self.completion_tokens, self.total_tokens - self.prompt_tokens)


class _Completion(BaseModel):
    model: str = ""
    choices: list[_Choice]
    usage: _Usage = _Usage()
    kept: bool = False  # only the gateway says it
    asked_first: str = ""


LIVE_GATEWAY_ID = "kazbek-demo"


@dataclass(frozen=True, slots=True)
class ChatModel:
    name: str
    base_url: str
    timeout: float
    key: str = field(default="", repr=False)
    options: Mapping[str, object] = field(default_factory=dict)
    price: Price | None = None
    # Who asks, for the gateway only: it picks the model and keeps count. None for a real model.
    about: Mapping[str, str | list[str]] | None = None
    transport: httpx.BaseTransport | None = field(default=None, repr=False)
    headers: Mapping[str, str] = field(default_factory=dict)
    thinks: int = 0  # tokens of thinking it can't be told to skip

    def asked_by(self, conversation: str, lang: str) -> Self:
        if self.about is None:
            return self
        return replace(self, about={"conversation": conversation, "lang": lang})

    def resting_on(self, sources: list[str]) -> Self:
        """The gateway may give a kept reply to another question only if its pages are here too."""
        return (
            self if self.about is None else replace(self, about={**self.about, "sources": sources})
        )

    def reply(self, system: str, question: str, *, max_tokens: int = 600) -> Reply:
        started = time.perf_counter()
        body = {
            "model": self.name,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": question},
            ],
            "temperature": 0,
            "max_tokens": max_tokens + self.thinks,
            **self.options,
            **({} if self.about is None else {"metadata": self.about}),
        }
        headers = {**self.headers, **({"Authorization": f"Bearer {self.key}"} if self.key else {})}
        try:
            with httpx.Client(transport=self.transport, timeout=self.timeout) as client:
                answer = client.post(
                    f"{self.base_url}/chat/completions", json=body, headers=headers
                )
        except httpx.HTTPError as error:
            message = f"{self.name}: {type(error).__name__}"
            slow = isinstance(error, httpx.ReadTimeout)
            hung = time.perf_counter() - started if slow else 0
            raise ModelError(message, retry_after=5, hung=hung) from error
        if not answer.is_success:
            refusal = refused(self.name, answer)
            if answer.status_code in _HOST_GAVE_UP:
                refusal.hung = time.perf_counter() - started
            raise refusal
        try:
            completion = _Completion.model_validate_json(answer.content)
            choice = completion.choices[0]
        except (ValidationError, IndexError) as error:
            message = f"{self.name}: a reply without text"
            raise BadReplyError(message) from error
        if choice.finish_reason not in {"stop", None}:
            message = f"{self.name}: stopped early ({choice.finish_reason})"
            usage = completion.usage
            raise BadReplyError(
                message, prompt_tokens=usage.prompt_tokens, completion_tokens=usage.written
            )
        return Reply(
            choice.message.content,
            self.name if self.about is None else completion.model,
            completion.usage.prompt_tokens,
            completion.usage.written,
            time.perf_counter() - started,
            self._dollars(completion.usage),
            completion.kept,
            completion.asked_first,
        )

    def _dollars(self, usage: _Usage) -> float | None:
        if self.about is not None:
            return usage.cost
        if self.price is None or not usage.prompt_tokens:
            return None
        read = usage.prompt_tokens * self.price.read
        written = usage.written * self.price.written
        return (read + written) / 1_000_000


def refused(name: str, answer: httpx.Response) -> ModelError:
    """Why a host said no, and how long to wait before asking again."""
    if _WHOLE_DAY.search(answer.text):
        message = f"{name}: the free allowance for today is used up"
        return ModelError(message, retry_after=A_DAY)
    if answer.status_code in _WAIT_AND_ASK_AGAIN or answer.is_server_error:
        return ModelError(f"{name}: HTTP {answer.status_code}", retry_after=_wait(answer))
    return ModelError(f"{name}: HTTP {answer.status_code} {answer.text[:300]}")


def _wait(answer: httpx.Response) -> float:
    try:
        return max(1.0, float(answer.headers.get("retry-after", "")))
    except ValueError:
        return 15.0


def first_reply(models: Sequence[ChatModel], system: str, question: str) -> tuple[Reply, list[str]]:
    """The first model that answers wins. Also returns why the ones before it didn't."""
    errors: list[ModelError] = []
    for model in models:
        try:
            return model.reply(system, question), [str(error) for error in errors]
        except ModelError as error:
            errors.append(error)
    reason = "; ".join(map(str, errors)) or "no model is set up"
    if errors and all(isinstance(error, BadReplyError) for error in errors):
        raise BadReplyError(reason)
    waits = [error.retry_after for error in errors if error.retry_after is not None]
    hung = sum(error.hung for error in errors)
    raise ModelError(reason, retry_after=min(waits, default=None), hung=hung)
