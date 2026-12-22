"""The dashboard's numbers about real traffic. The judge's own requests are kept apart: they are
our cost of checking, not the price of an answer."""

from collections import defaultdict
from collections.abc import Iterable, Sequence
from dataclasses import dataclass

from pydantic import BaseModel

from quality.core.catalog import MODELS
from quality.core.routes import JUDGES, Lang, RouteName
from quality.core.statistics import percentile
from quality.services.traces import Asked, CacheHit, Kind, Outcome, Request, Traces, Try

ENOUGH = 20  # requests before a p95 means anything
_NEWEST = 120
_FALLBACKS = 60


class Conversation(BaseModel):
    at: float
    route: RouteName
    lang: Lang | None
    messages: int  # answers people saw
    requests: int
    tokens: int
    dollars: float
    seconds: float
    models: list[str]
    cache: CacheHit
    fell_back: bool
    kind: Kind | None  # how the last one ended
    judged: int
    backed: int


class RouteNumbers(BaseModel):
    route: RouteName
    step: str
    requests: int
    failed: int
    p50: float | None
    p95: float | None
    tokens_read: int
    tokens_wrote: int
    dollars_per_1000: float
    from_cache: int
    fell_back: int


class Fallback(BaseModel):
    at: float
    route: RouteName
    wanted: str
    model: str | None  # None when no other model answered either
    reason: str


class CacheNumbers(BaseModel):
    exact: int
    near: int
    asked: int  # requests that were allowed to come from the cache
    saved: float
    reused_tokens: int
    read_tokens: int


class Overview(BaseModel):
    now: float
    since: float
    conversations: list[Conversation]
    conversation_count: int
    routes: list[RouteNumbers]
    fallbacks: list[Fallback]
    fallback_count: int
    cache: CacheNumbers
    judge: str | None
    judged: int
    backed: int
    not_judged: int
    dollars: float
    judging_dollars: float


def look_back(traces: Traces, now: float, since: float) -> Overview:
    every = [one for one in traces.requests(since) if one.state != "open"]
    asked = [one for one in every if one.route not in JUDGES]
    outcomes = traces.outcomes(since)
    chats = _conversations(asked, outcomes)
    fallbacks = _fallbacks(asked, traces.tries(since))
    verdicts = [one for one in outcomes if one.backed is not None]
    judge = verdicts[-1].judge if verdicts else None
    counted = [one for one in verdicts if one.judge == judge]  # one number never mixes two judges
    cacheable = [one for one in asked if one.route == "chatbot"]
    return Overview(
        now=now,
        since=since,
        conversations=chats[-_NEWEST:],
        conversation_count=len(chats),
        routes=_routes(asked),
        fallbacks=fallbacks[-_FALLBACKS:][::-1],
        fallback_count=len(fallbacks),
        cache=CacheNumbers(
            exact=sum(one.cache == "exact" for one in cacheable),
            near=sum(one.cache == "near" for one in cacheable),
            asked=len(cacheable),
            saved=sum(one.saved for one in cacheable),
            reused_tokens=sum(one.tokens.reused for one in asked),
            read_tokens=sum(one.tokens.read for one in asked),
        ),
        judge=judge,
        judged=len(counted),
        backed=sum(bool(one.backed) for one in counted),
        not_judged=sum(one.state == "not judged" for one in outcomes),
        dollars=sum(one.dollars for one in asked),
        judging_dollars=sum(one.dollars for one in every if one.route in JUDGES),
    )


@dataclass(frozen=True, slots=True)
class _Chat:
    requests: list[Request]
    outcomes: list[Outcome]


def _conversations(asked: Iterable[Request], outcomes: Iterable[Outcome]) -> list[Conversation]:
    chats: dict[str, _Chat] = defaultdict(lambda: _Chat([], []))
    for one in asked:
        chats[one.conversation].requests.append(one)
    for outcome in outcomes:
        chats[outcome.conversation].outcomes.append(outcome)
    return sorted((_conversation(chat) for chat in chats.values()), key=lambda chat: chat.at)


def _conversation(chat: _Chat) -> Conversation:
    everything: list[Asked | Outcome] = [*chat.requests, *chat.outcomes]
    first = min(everything, key=lambda one: one.at)
    judged = [one for one in chat.outcomes if one.backed is not None]
    caches: list[CacheHit] = [one.cache for one in chat.requests if one.cache]
    return Conversation(
        at=first.at,
        route=first.route,
        lang=first.lang,
        messages=len(chat.outcomes),
        requests=len(chat.requests),
        tokens=sum(one.tokens.total for one in chat.requests),
        dollars=sum(one.dollars for one in chat.requests),
        seconds=sum(one.seconds or 0 for one in chat.requests),
        models=list(dict.fromkeys(_label(one.model) for one in chat.requests if one.model)),
        cache=caches[-1] if caches else "",
        fell_back=any(one.fell_back for one in chat.requests),
        kind=chat.outcomes[-1].kind if chat.outcomes else None,
        judged=len(judged),
        backed=sum(bool(one.backed) for one in judged),
    )


def _routes(asked: Iterable[Request]) -> list[RouteNumbers]:
    groups: dict[tuple[RouteName, str], list[Request]] = defaultdict(list)
    for one in asked:
        groups[one.route, one.step].append(one)
    return [_route(*name, requests) for name, requests in sorted(groups.items())]


def _route(route: RouteName, step: str, requests: Sequence[Request]) -> RouteNumbers:
    times = [one.seconds for one in requests if one.state == "done" and one.seconds is not None]
    return RouteNumbers(
        route=route,
        step=step,
        requests=len(requests),
        failed=sum(one.state != "done" for one in requests),
        p50=percentile(times, 0.5) if times else None,
        p95=percentile(times, 0.95) if len(times) >= ENOUGH else None,
        tokens_read=sum(one.tokens.read for one in requests),
        tokens_wrote=sum(one.tokens.wrote for one in requests),
        dollars_per_1000=sum(one.dollars for one in requests) / len(requests) * 1000,
        from_cache=sum(bool(one.cache) for one in requests),
        fell_back=sum(one.fell_back for one in requests),
    )


def _fallbacks(asked: Iterable[Request], tries: Iterable[Try]) -> list[Fallback]:
    """Every time a model that should have answered didn't."""
    by_id = {one.id: one for one in asked}
    return [
        Fallback(
            at=request.at,
            route=request.route,
            wanted=_label(one.model),
            model=_label(request.model) if request.model else None,
            reason=one.reason,
        )
        for one in tries
        if not one.ok and (request := by_id.get(one.request))
    ]


def _label(model: str) -> str:
    return MODELS[model].label if model in MODELS else model
