"""The models we may ask, and what each would cost on its paid plan. We pay nothing.

Prices are from docs/platforms/, in dollars for a million tokens.
"""

from collections.abc import Mapping
from dataclasses import dataclass, field, replace
from typing import Literal, Self

from pydantic import JsonValue

type Provider = Literal["google", "cloudflare"]

# Without this an open model thinks aloud first: ten times slower, for a one-line answer.
_NO_THINKING: Mapping[str, JsonValue] = {"chat_template_kwargs": {"enable_thinking": False}}


@dataclass(frozen=True, slots=True)
class Tokens:
    read: int = 0
    wrote: int = 0
    reused: int = 0  # the part of `read` the provider took from its own prompt cache

    def __add__(self, other: Self) -> Self:
        return replace(
            self,
            read=self.read + other.read,
            wrote=self.wrote + other.wrote,
            reused=self.reused + other.reused,
        )

    @property
    def total(self) -> int:
        return self.read + self.wrote


NO_TOKENS = Tokens()


@dataclass(frozen=True, slots=True)
class Model:
    name: str  # what the provider calls it
    label: str  # what people read
    provider: Provider
    read: float
    wrote: float
    reused: float | None = None  # None when the price list has no discount for reused tokens
    options: Mapping[str, JsonValue] = field(default_factory=dict)

    @property
    def allowance(self) -> str:
        """What a "day used up" applies to: one model at Google, the account at Cloudflare."""
        return self.name if self.provider == "google" else self.provider

    def writes(self, asked: int) -> int:
        """The most it may write: its own room, where `options` sets one, replaces the request's."""
        own = self.options.get("max_tokens")
        return own if isinstance(own, int) else asked

    def dollars(self, tokens: Tokens) -> float:
        cheap = tokens.reused if self.reused is not None else 0
        full = (tokens.read - cheap) * self.read + tokens.wrote * self.wrote
        return (full + cheap * (self.reused or 0)) / 1_000_000


GEMINI_35 = "gemini-3.5-flash-lite"
GEMINI_31 = "gemini-3.1-flash-lite"
GEMINI_38 = "gemini-3.8-flash"
GEMMA = "@cf/google/gemma-4-26b-a4b-it"
GLM = "@cf/zai-org/glm-4.7-flash"
GPT_OSS = "@cf/openai/gpt-oss-120b"
DEEPSEEK = "@cf/deepseek-ai/deepseek-v4.1-flash-1214"
INKLING = "@cf/thinkingmachines/inkling-2-small"
# Measured beside the others for the README's table; no route asks them (docs/decisions.md).
GLM_53 = "@cf/zai-org/glm-5.3"
QWEN = "@cf/qwen/qwen3.8-27b"

MODELS: Mapping[str, Model] = {
    model.name: model
    for model in (
        Model(GEMINI_35, "Gemini 3.5 Flash-Lite", "google", 0.30, 2.50, 0.03),
        Model(GEMINI_31, "Gemini 3.1 Flash-Lite", "google", 0.25, 1.50, 0.025),
        Model(GEMINI_38, "Gemini 3.8 Flash", "google", 0.75, 3.75, 0.075),
        Model(GEMMA, "Gemma 4 26B", "cloudflare", 0.10, 0.30, options=_NO_THINKING),
        Model(GLM, "GLM 4.7 Flash", "cloudflare", 0.06, 0.40, options=_NO_THINKING),
        Model(
            GPT_OSS, "gpt-oss-120b", "cloudflare", 0.35, 0.75, options={"reasoning_effort": "low"}
        ),
        Model(
            DEEPSEEK,
            "DeepSeek V4.1 Flash",
            "cloudflare",
            0.30,
            1.20,
            options={"reasoning_effort": "none"},
        ),
        # Its thinking can't be turned off (Cloudflare's page, 22 Dec 2026): nothing is sent.
        Model(GLM_53, "GLM 5.3", "cloudflare", 1.40, 4.40),
        Model(QWEN, "Qwen 3.8 27B", "cloudflare", 0.45, 3.20, options=_NO_THINKING),
        # It thinks all the same, which counts as written: it needs the room.
        Model(
            INKLING,
            "Inkling 2 Small",
            "cloudflare",
            0.30,
            1.00,
            options={"reasoning_effort": "none", "max_tokens": 5_500},
        ),
    )
}
