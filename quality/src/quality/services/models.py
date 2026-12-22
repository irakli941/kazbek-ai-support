"""Asks one model one time, and says plainly how it ended. No reply text is ever logged."""

import json
import logging
import re
import time
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

import httpx2
from pydantic import BaseModel, JsonValue, ValidationError

from quality.core.catalog import MODELS, NO_TOKENS, Model, Provider, Tokens
from quality.services.settings import Settings

# httpx2 logs every address it calls, and Cloudflare's holds the account id.
logging.getLogger("httpx2").setLevel(logging.WARNING)

_GEMINI = "https://generativelanguage.googleapis.com/v1beta/openai"
_CLOUDFLARE = "https://api.cloudflare.com/client/v4/accounts/{}/ai/v1"
# Gemini's day, and the Cloudflare AI Gateway's daily spending stop (docs/specs/ai-spend-stop.md).
_WHOLE_DAY = re.compile(r"per\s?day|daily|spending limit", re.IGNORECASE)
_AI_GATEWAY = "kazbek-dev"  # this computer's, not the live demo's
_DAY_STARTS = {"google": ZoneInfo("America/Los_Angeles"), "cloudflare": UTC}
_LONGEST_REST = 60.0
# Gemini refuses a tool call that another model made, unless its missing signature is waved through:
# https://ai.google.dev/gemini-api/docs/thought-signatures
_NO_SIGNATURE: JsonValue = {"google": {"thought_signature": "skip_thought_signature_validator"}}


class ModelError(Exception):
    """No usable reply. The message is ours, never the provider's, which may quote the chat."""

    def __init__(
        self,
        reason: str,
        *,
        tokens: Tokens = NO_TOKENS,
        rest: float = 0,
        whole_allowance: bool = False,
    ) -> None:
        super().__init__(reason)
        self.tokens = tokens  # a cut-off reply is paid for too
        self.rest = rest  # seconds to leave the model alone
        self.whole_allowance = whole_allowance


class _Details(BaseModel):
    cached_tokens: int | None = 0


class _Usage(BaseModel):
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
    prompt_tokens_details: _Details | None = None

    def tokens(self) -> Tokens:
        reused = self.prompt_tokens_details.cached_tokens if self.prompt_tokens_details else 0
        # Thinking is charged as writing, and some models count it only in the total.
        wrote = max(self.completion_tokens, self.total_tokens - self.prompt_tokens)
        return Tokens(self.prompt_tokens, wrote, min(reused or 0, self.prompt_tokens))


class _Message(BaseModel):
    content: str | None = None
    tool_calls: list[JsonValue] | None = None


class _Choice(BaseModel):
    message: _Message
    finish_reason: str | None = None


class _Completion(BaseModel):
    choices: list[_Choice]
    usage: _Usage | None = None


class _Vector(BaseModel):
    embedding: list[float]


class _Vectors(BaseModel):
    data: list[_Vector]


@dataclass(frozen=True, slots=True)
class Reply:
    body: Mapping[str, JsonValue]
    text: str
    tokens: Tokens
    seconds: float


def _until_new_day(provider: Provider) -> float:
    now = datetime.now(_DAY_STARTS[provider])
    tomorrow = (now + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
    return max(60.0, (tomorrow.astimezone(UTC) - now.astimezone(UTC)).total_seconds())


def _busy(answer: httpx2.Response, provider: Provider) -> ModelError:
    status = answer.status_code
    if status == httpx2.codes.TOO_MANY_REQUESTS and _WHOLE_DAY.search(answer.text):
        rest = _until_new_day(provider)
        return ModelError("free allowance for today used up", rest=rest, whole_allowance=True)
    try:
        rest = float(answer.headers.get("retry-after", ""))
    except ValueError:
        rest = 15
    reason = "too many requests" if status == httpx2.codes.TOO_MANY_REQUESTS else "overloaded"
    return ModelError(f"{reason} (HTTP {status})", rest=min(max(rest, 1), _LONGEST_REST))


def read_reply(content: bytes, seconds: float) -> Reply:
    try:
        completion = _Completion.model_validate_json(content)
        choice = completion.choices[0]
        body = json.loads(content)
    except (ValidationError, IndexError) as error:
        message = "a reply that can't be read"
        raise ModelError(message) from error
    tokens = (completion.usage or _Usage()).tokens()
    text = (choice.message.content or "").strip()
    calls = choice.message.tool_calls
    if choice.finish_reason == "length":
        message = "cut off in the middle"
        raise ModelError(message, tokens=tokens)
    if not calls and choice.finish_reason not in {"stop", None}:
        # The chatbot refuses such a reply, so kept for a day it would fail the question for a day.
        message = "stopped early"
        raise ModelError(message, tokens=tokens)
    if not text and not calls:
        message = "an empty reply"
        raise ModelError(message, tokens=tokens)
    return Reply(body, text, tokens, seconds)


def fit_messages(messages: JsonValue, provider: Provider) -> JsonValue:
    """A chat can move between providers in the middle, and each has its own extra fields."""
    if not isinstance(messages, list):
        return messages
    return [_fit(message, provider) for message in messages]


def _fit(message: JsonValue, provider: Provider) -> JsonValue:
    if not isinstance(message, dict):
        return message
    # Cloudflare fills in fields like `function_call: null`, and Gemini refuses a chat with one.
    message = {
        key: value for key, value in message.items() if value is not None or key == "content"
    }
    if not isinstance(calls := message.get("tool_calls"), list):
        return message
    fitted: list[JsonValue] = []
    for number, call in enumerate(calls):
        if not isinstance(call, dict):
            fitted.append(call)
        elif provider != "google":
            fitted.append({key: value for key, value in call.items() if key != "extra_content"})
        elif number == 0 and "extra_content" not in call:
            fitted.append({**call, "extra_content": _NO_SIGNATURE})
        else:
            fitted.append(call)
    return {**message, "tool_calls": fitted}


@dataclass(frozen=True, slots=True)
class Models:
    settings: Settings
    transport: httpx2.AsyncBaseTransport | None = field(default=None, repr=False)

    def ready(self, model: Model) -> bool:
        """Whether there is a key for it."""
        match model.provider:
            case "google":
                return bool(self.settings.gemini_api_key.get_secret_value())
            case "cloudflare":
                return bool(self.settings.cloudflare_api_token.get_secret_value())

    def _address(self, provider: Provider) -> tuple[str, str]:
        match provider:
            case "google":
                return _GEMINI, self.settings.gemini_api_key.get_secret_value()
            case "cloudflare":
                url = _CLOUDFLARE.format(self.settings.cloudflare_account_id)
                return url, self.settings.cloudflare_api_token.get_secret_value()

    async def _post(
        self, provider: Provider, path: str, body: JsonValue, patience: float, session: str
    ) -> httpx2.Response:
        url, key = self._address(provider)
        headers = {"Authorization": f"Bearer {key}"} if key else {}
        if provider == "cloudflare":
            headers["cf-aig-gateway-id"] = _AI_GATEWAY
        if provider == "cloudflare" and session:
            headers["x-session-affinity"] = session  # so a long chat meets its own prompt cache
        try:
            async with httpx2.AsyncClient(transport=self.transport, timeout=patience) as client:
                answer = await client.post(f"{url}/{path}", json=body, headers=headers)
        except httpx2.ConnectError as error:
            message = "can't be reached"
            raise ModelError(message, rest=5) from error
        except httpx2.TimeoutException as error:
            message = f"no answer in {patience:.0f} seconds"
            raise ModelError(message, rest=5) from error
        except httpx2.HTTPError as error:
            message = "the connection broke"
            raise ModelError(message) from error
        if answer.status_code in {408, 429} or answer.is_server_error:
            raise _busy(answer, provider)
        if not answer.is_success:
            message = f"refused the request (HTTP {answer.status_code})"
            raise ModelError(message)
        return answer

    async def ask(
        self, name: str, body: Mapping[str, JsonValue], patience: float, session: str = ""
    ) -> Reply:
        model = MODELS[name]
        sent: dict[str, JsonValue] = {
            **body,
            **model.options,
            "model": name,
            "messages": fit_messages(body.get("messages"), model.provider),
        }
        started = time.perf_counter()
        answer = await self._post(model.provider, "chat/completions", sent, patience, session)
        return read_reply(answer.content, time.perf_counter() - started)

    async def vectors(self, name: str, texts: Sequence[str]) -> list[list[float]]:
        """Only to compare: evals/near.py."""
        body: JsonValue = {"model": name, "input": list(texts)}
        answer = await self._post("cloudflare", "embeddings", body, 5, "")
        try:
            found = _Vectors.model_validate_json(answer.content)
        except ValidationError as error:
            message = "vectors that can't be read"
            raise ModelError(message) from error
        if len(found.data) != len(texts):
            message = "too few vectors"
            raise ModelError(message)
        return [one.embedding for one in found.data]
