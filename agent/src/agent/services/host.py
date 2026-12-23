"""The free host's own models, through its binding instead of an address
(docs/specs/live-agent.md)."""

import json
import logging
from collections.abc import Awaitable, Callable, Mapping
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from http import HTTPStatus

import httpx2
from pydantic import JsonValue

from agent.services.chat_models import ChatModel

# Asked in this order, by the rule and the tables of 22 Dec 2026 (docs/decisions.md).
MODELS = (
    "@cf/deepseek-ai/deepseek-v4.1-flash-1214",
    "@cf/thinkingmachines/inkling-2-small",
    "@cf/google/gemma-4-26b-a4b-it",
)
GATEWAY_ID = "kazbek-demo"  # the demo's, with its daily cap (docs/specs/ai-spend-stop.md)
# What Cloudflare charges, in dollars for a million tokens read and written (docs/platforms/).
# The chatbot has the same numbers: the parts don't import each other (ADR 0008).
PRICES = {
    "@cf/google/gemma-4-26b-a4b-it": (9_091 * 0.011 / 1_000, 27_273 * 0.011 / 1_000),
    "@cf/deepseek-ai/deepseek-v4.1-flash-1214": (0.30, 1.20),
    "@cf/thinkingmachines/inkling-2-small": (0.30, 1.00),
}
# Without this Gemma thinks aloud first, which is several times slower.
NO_THINKING: Mapping[str, JsonValue] = {"chat_template_kwargs": {"enable_thinking": False}}
# Two have their own word for it (docs/platforms/cloudflare-workers-ai.md, 22 Dec 2026). Inkling
# thinks all the same, which counts as written: it needs the room.
OWN_WORDS: Mapping[str, Mapping[str, JsonValue]] = {
    "@cf/deepseek-ai/deepseek-v4.1-flash-1214": {"reasoning_effort": "none"},
    "@cf/thinkingmachines/inkling-2-small": {"reasoning_effort": "none", "max_tokens": 5500},
}

DOLLARS_A_DAY = 0.20  # the agent's share of the demo's $0.50; the chat has the rest
_LETTERS_A_TOKEN = 3  # counting high is the safe side when the host says nothing
LOG = logging.getLogger(__name__)

type RunModel = Callable[[str, Mapping[str, JsonValue]], Awaitable[Mapping[str, JsonValue]]]


class HostError(Exception):
    """The host's model failed. `used_up` when no model may be asked again today."""

    def __init__(self, reason: str, *, used_up: bool = False) -> None:
        super().__init__(reason)
        self.used_up = used_up


def until_tomorrow(now: float) -> float:
    """The gateway's day, and ours, start at midnight UTC."""
    today = datetime.fromtimestamp(now, UTC).replace(hour=0, minute=0, second=0, microsecond=0)
    return (today + timedelta(days=1)).timestamp() - now


@dataclass(frozen=True, slots=True)
class HostTransport(httpx2.AsyncBaseTransport):
    """Sends a model request to the host's own models instead of over the network, so the checks
    on what comes back are the ones the agent already has."""

    run: RunModel

    async def handle_async_request(self, request: httpx2.Request) -> httpx2.Response:
        body = json.loads(request.content)
        try:
            result = dict(await self.run(body.pop("model"), body))
        except HostError as error:
            LOG.warning("the host's model failed: %s", error)
            if error.used_up:  # "per day" is what makes the agent rest the model until tomorrow
                return httpx2.Response(HTTPStatus.TOO_MANY_REQUESTS, text="used up per day")
            return httpx2.Response(HTTPStatus.SERVICE_UNAVAILABLE)
        return httpx2.Response(HTTPStatus.OK, json=openai_shaped(result))


def openai_shaped(result: Mapping[str, JsonValue]) -> Mapping[str, JsonValue]:
    """Some of the host's models answer in its older shape: the text in `response`, the tool
    calls beside it with their arguments as an object."""
    if "choices" in result:
        return result
    calls = result.get("tool_calls")
    message: dict[str, JsonValue] = {"role": "assistant", "content": result.get("response")}
    if isinstance(calls, list) and calls:
        message["tool_calls"] = [
            {
                "id": f"call_{place}",
                "type": "function",
                "function": {
                    "name": call.get("name"),
                    "arguments": _as_text(call.get("arguments")),
                },
            }
            for place, call in enumerate(calls)
            if isinstance(call, dict)
        ]
    shaped: dict[str, JsonValue] = {"choices": [{"message": message}]}
    if usage := result.get("usage"):
        shaped["usage"] = usage
    return shaped


def _as_text(arguments: JsonValue) -> str:
    """Some models send the arguments as text already, others as an object."""
    return (
        arguments if isinstance(arguments, str) else json.dumps(arguments or {}, ensure_ascii=False)
    )


def host_models(run: RunModel) -> list[ChatModel]:
    return [
        ChatModel(
            name,
            "https://the-host",
            timeout=30,
            turn_seconds=90,
            options=OWN_WORDS.get(name, NO_THINKING),
            transport=HostTransport(run),
        )
        for name in MODELS
    ]


def cost(model: str, body: Mapping[str, JsonValue], result: Mapping[str, JsonValue]) -> float:
    """What one call cost, in dollars, erring high. A model without a price stops the day."""
    price = PRICES.get(model)
    if price is None:
        return DOLLARS_A_DAY
    read = len(json.dumps(body, ensure_ascii=False)) / _LETTERS_A_TOKEN
    written = _number(body.get("max_tokens"), 1_500)
    usage = result.get("usage")
    if isinstance(usage, Mapping):
        read = _number(usage.get("prompt_tokens"), read)
        written = _number(usage.get("completion_tokens"), written)
        # Thinking is charged as writing, and some models count it only in the total.
        written = max(written, _number(usage.get("total_tokens"), 0) - read)
    return (read * price[0] + written * price[1]) / 1_000_000


def _number(reported: object, otherwise: float) -> float:
    return float(reported) if isinstance(reported, int | float) and reported >= 0 else otherwise
