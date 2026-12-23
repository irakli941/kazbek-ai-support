"""Which models answer what, in which order, and what each kind of request may use in a day.

Why this order: docs/specs/quality-gateway.md, "Compared".
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Literal

from quality.core.catalog import (
    DEEPSEEK,
    GEMINI_31,
    GEMINI_35,
    GEMMA,
    GLM,
    GPT_OSS,
    INKLING,
    MODELS,
)

type RouteName = Literal["chatbot", "agent", "judge", "second-judge"]
type Lang = Literal["en", "ka", "latin"]


@dataclass(frozen=True, slots=True)
class Limit:
    requests: int
    tokens: int


@dataclass(frozen=True, slots=True)
class Route:
    models: Sequence[str]
    demo: Sequence[str]  # for visitors from anywhere: none of Google's
    patience: float  # seconds a hosted model gets
    limit: Limit
    exact: bool = False
    near: bool = False
    latin: Sequence[str] = ()  # for Georgian typed in Latin letters, when it differs

    def order(self, lang: Lang | None, *, demo: bool) -> Sequence[str]:
        if demo:
            return self.demo
        return self.latin if lang == "latin" and self.latin else self.models


ROUTES: Mapping[RouteName, Route] = {
    "chatbot": Route(
        models=(GEMMA, GEMINI_35, GLM),
        latin=(GEMINI_35, GEMMA, GLM),
        demo=(INKLING, DEEPSEEK, GEMMA),
        patience=12,
        limit=Limit(2_000, 3_000_000),
        exact=True,
        near=True,
    ),
    "agent": Route(
        models=(GEMINI_35, GEMINI_31, GEMMA),
        demo=(DEEPSEEK, INKLING, GEMMA),
        patience=30,
        limit=Limit(2_000, 8_000_000),
    ),
    # One model each: a score from a judge that wasn't checked would look like any other. The limit
    # is low because gpt-oss takes about 21 neurons of the 10,000 a day that shoppers need too.
    "judge": Route(
        models=(GLM,), demo=(GLM,), patience=60, limit=Limit(200, 1_000_000), exact=True
    ),
    "second-judge": Route(
        models=(GPT_OSS,), demo=(GPT_OSS,), patience=60, limit=Limit(200, 1_000_000), exact=True
    ),
}
# Both read an answer, and one "no" is enough. Why these two: docs/decisions.md.
JUDGES: Sequence[RouteName] = ("judge", "second-judge")


def problems_for_demo() -> list[str]:
    """Google's free tier isn't for visitors from the EEA, the UK and Switzerland."""
    return [
        f"{name} asks {model}"
        for name, route in ROUTES.items()
        for model in route.demo
        if MODELS[model].provider != "cloudflare"
    ]
