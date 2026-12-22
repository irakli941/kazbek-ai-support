"""Stands in for the model providers, at the edge of the network."""

import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field

import httpx2
from pydantic import JsonValue, SecretStr

from quality.core.routes import Lang, RouteName
from quality.services.gateway import Ask, Gateway, Metadata
from quality.services.models import Models
from quality.services.settings import Settings
from quality.services.traces import Traces

SAID = "my boots are too small"


def reply(text: str = "Yes. [1]", *, read: int = 100, wrote: int = 10) -> httpx2.Response:
    body = {
        "choices": [{"message": {"role": "assistant", "content": text}, "finish_reason": "stop"}],
        "usage": {"prompt_tokens": read, "completion_tokens": wrote},
    }
    return httpx2.Response(200, json=body)


@dataclass
class Providers:
    """What each model says next. The last thing is said again and again."""

    says: dict[str, list[httpx2.Response | Exception]] = field(default_factory=dict)
    same: bool | Exception = False  # what the model that compares two questions says
    down: bool = False
    asked: list[str] = field(default_factory=list)
    bodies: list[Mapping[str, JsonValue]] = field(default_factory=list)
    gateways: list[str | None] = field(default_factory=list)  # the AI Gateway each call named
    compared: list[Mapping[str, str]] = field(default_factory=list)
    opened: list[Traces] = field(default_factory=list)

    def __call__(self, request: httpx2.Request) -> httpx2.Response:
        body = json.loads(request.content)
        model = body["model"]
        if self.down:
            raise httpx2.ConnectError(model)
        if body["messages"][0]["content"].startswith("Two shoppers"):
            self.compared.append(json.loads(body["messages"][1]["content"]))
            if isinstance(self.same, Exception):
                raise self.same
            return reply("Yes" if self.same else "no", read=50, wrote=1)
        self.asked.append(model)
        self.bodies.append(body)
        self.gateways.append(request.headers.get("cf-aig-gateway-id"))
        script = self.says.get(model, [reply()])
        said = script.pop(0) if len(script) > 1 else script[0]
        if isinstance(said, Exception):
            raise said
        return said


def settings(**more: object) -> Settings:
    keys = {
        "gemini_api_key": SecretStr("g"),
        "cloudflare_api_token": SecretStr("c"),
        "cloudflare_account_id": "account",
    }
    return Settings.model_validate({**keys, **more})


def gateway(providers: Providers, clock: list[float] | None = None, **more: object) -> Gateway:
    chosen = settings(**more)
    models = Models(chosen, httpx2.MockTransport(providers))
    built = Gateway(chosen, Traces(":memory:"), models)
    providers.opened.append(built.traces)
    if clock is not None:
        built.clock = lambda: clock[0]
    return built


def ask(  # noqa: PLR0913 - a request has this many parts
    question: str = SAID,
    *,
    route: RouteName = "chatbot",
    lang: Lang | None = "en",
    system: str = "Passages: [1] Boots",
    conversation: str = "c1",
    sources: Sequence[str] = ("boots", "tents"),
    max_tokens: int = 100,
) -> Ask:
    return Ask(
        model=route,
        metadata=Metadata(conversation=conversation, lang=lang, sources=list(sources)),
        messages=[{"role": "system", "content": system}, {"role": "user", "content": question}],
        max_tokens=max_tokens,
    )
