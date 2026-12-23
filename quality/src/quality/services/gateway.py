"""One request, from the moment it arrives to the reply: cache, limits, then model after model."""

import hashlib
import json
import logging
import time
import uuid
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field, replace
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, JsonValue, StringConstraints

from quality.core.cache import Cache, Kept, Question, fingerprint, split_question
from quality.core.catalog import MODELS, NO_TOKENS, Tokens
from quality.core.near import READER, same_question, says_same
from quality.core.routes import JUDGES, ROUTES, Lang, RouteName
from quality.services.models import ModelError, Models
from quality.services.settings import Settings
from quality.services.traces import Asked, CacheHit, Ending, Traces, Try

LOG = logging.getLogger("quality")
_READING = 3.0  # seconds to compare two questions. After that, answering is quicker

type Name = Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9_.:-]{1,80}$")]


class Metadata(BaseModel):
    """Who asks. OpenAI's own field for this, so any client library can send it."""

    model_config = ConfigDict(extra="forbid")

    conversation: Name
    step: Name = "answer"
    lang: Lang | None = None
    # What the answer may rest on, in the order the prompt has it. Two questions share a reply only
    # when these allow it, so a part that doesn't send them never gets another question's reply.
    sources: Annotated[list[Name], Field(max_length=20)] = []


class Ask(BaseModel):
    """The part of the OpenAI-style request that our parts use. Anything else is refused."""

    model_config = ConfigDict(extra="forbid")

    model: RouteName
    metadata: Metadata
    messages: Annotated[list[dict[str, JsonValue]], Field(min_length=1, max_length=400)]
    temperature: Annotated[float, Field(ge=0, le=2)] = 0
    max_tokens: Annotated[int, Field(ge=1, le=8000)] = 1000
    tools: list[JsonValue] | None = None
    stream: Literal[False] = False

    def body(self) -> dict[str, JsonValue]:
        kept = self.model_dump(include={"messages", "temperature", "max_tokens"})
        return {**kept, "tools": self.tools} if self.tools else kept


@dataclass(frozen=True, slots=True)
class Answer:
    body: Mapping[str, JsonValue]
    model: str
    text: str


class NoAnswerError(Exception):
    """No model answered, or the day's limit is reached. Says when to come back."""

    def __init__(self, reason: str, *, retry_after: float, limit: bool = False) -> None:
        super().__init__(reason)
        self.retry_after = retry_after
        self.limit = limit


def hidden(conversation: str) -> str:
    """A part's own number for a chat may open it. Only we need to tell two chats apart."""
    return hashlib.blake2b(conversation.encode(), digest_size=8).hexdigest()


def _to_midnight(now: float) -> float:
    return 86_400 - now % 86_400


def _most(body: Mapping[str, JsonValue], max_tokens: int) -> int:
    """No model makes more than one token of a byte, so a try can't use more than this."""
    return len(json.dumps(body, ensure_ascii=False).encode()) + max_tokens


@dataclass(slots=True)
class _Work:
    """What one request used so far, over all its tries."""

    asked: Asked
    wanted: str | None
    started: float = field(default_factory=time.perf_counter)
    model: str | None = None
    cache: CacheHit = ""
    tokens: Tokens = NO_TOKENS
    dollars: float = 0
    saved: float = 0

    def used(self, model: str, tokens: Tokens) -> None:
        self.tokens += tokens
        self.dollars += MODELS[model].dollars(tokens)

    @property
    def usage(self) -> JsonValue:
        """What this request took, over all its tries: nothing when the same was asked before."""
        return {
            "prompt_tokens": self.tokens.read,
            "completion_tokens": self.tokens.wrote,
            "total_tokens": self.tokens.total,
            "cost": self.dollars,
        }

    def ending(self, state: Literal["done", "failed", "refused"], reason: str = "") -> Ending:
        return Ending(
            state=state,
            seconds=time.perf_counter() - self.started,
            model=self.model,
            wanted=self.wanted,
            cache=self.cache,
            tokens=self.tokens,
            dollars=self.dollars,
            saved=self.saved,
            reason=reason,
        )


@dataclass(slots=True)
class Gateway:
    settings: Settings
    traces: Traces
    models: Models
    cache: Cache = field(default_factory=Cache)
    clock: Callable[[], float] = time.time
    _resting: dict[str, tuple[float, str]] = field(default_factory=dict)

    def order(self, route: RouteName, lang: Lang | None) -> Sequence[str]:
        # A judge is one checked model already, and stays that one.
        if (only := self.settings.only_model) and route not in JUDGES:
            return [only] if self.models.ready(MODELS[only]) else []
        order = ROUTES[route].order(lang, demo=self.settings.public_demo)
        return [model for model in order if self.models.ready(MODELS[model])]

    async def answer(self, ask: Ask) -> Answer:
        about = ask.metadata
        asked = Asked(
            id=uuid.uuid4().hex,
            at=self.clock(),
            conversation=hidden(about.conversation),
            route=ask.model,
            step=about.step,
            lang=about.lang,
        )
        self.traces.begin(asked)
        order = self.order(ask.model, about.lang)
        work = _Work(asked, order[0] if order else None)
        try:
            answer = await self._answer(ask, order, work)
        except NoAnswerError as error:
            state: Literal["refused", "failed"] = "refused" if error.limit else "failed"
            self.traces.end(asked.id, work.ending(state, str(error)))
            LOG.warning("%s: %s", ask.model, error)
            raise
        except BaseException as error:
            self.traces.end(asked.id, work.ending("failed", type(error).__name__))
            raise
        self.traces.end(asked.id, work.ending("done"))
        return replace(answer, body={**answer.body, "usage": work.usage, "kept": bool(work.cache)})

    async def _answer(self, ask: Ask, order: Sequence[str], work: _Work) -> Answer:
        route = ROUTES[ask.model]
        body = ask.body()
        # The order of models is part of the key: a question in Latin letters asks others first.
        key = fingerprint(ask.model, list(order), body)
        single = (
            split_question({**body, "route": ask.model}, ask.metadata.sources)
            if route.near
            else None
        )
        now = self.clock()
        if route.exact and (kept := self.cache.exact(key, now)):
            return self._from_cache(work, kept, "exact")
        if single and (kept := await self._near(work, single, now)):
            return self._from_cache(work, kept, "near")
        answer = await self._ask_models(ask, body, order, work)
        if route.exact and answer.model == work.wanted:  # a stand-in's reply isn't kept for a day
            kept = Kept(answer.body, answer.text, answer.model, work.dollars, now + self.cache.keep)
            self.cache.put(key, kept, single)
        return answer

    def _from_cache(self, work: _Work, kept: Kept, how: CacheHit) -> Answer:
        work.cache, work.model, work.saved = how, kept.model, kept.dollars
        return Answer(kept.reply, kept.model, kept.text)

    async def _near(self, work: _Work, asked: Question, now: float) -> Kept | None:
        known = self.cache.closest(asked, now)
        if known is None or not self.models.ready(MODELS[READER]) or self._rests(READER):
            return None
        both = same_question(asked.text, known.question.text)
        most = _most(both, 0)
        if not self.traces.set_aside(work.asked, most, self.settings.limit(work.asked.route)):
            return None
        started = time.perf_counter()
        tokens, shared = NO_TOKENS, False
        try:
            reply = await self.models.ask(READER, both, _READING, work.asked.conversation)
            tokens, shared = reply.tokens, says_same(reply.text)
        except ModelError as error:
            tokens = error.tokens
            LOG.warning("no near-same lookup: %s", error)
        work.used(READER, tokens)
        # Never a fallback: nobody waited for this model's answer.
        one = Try(work.asked.id, READER, True, "", time.perf_counter() - started)  # noqa: FBT003
        self.traces.tried(one, aside=most, used=tokens.total)
        return known.for_question(asked) if shared else None

    async def _ask_models(
        self, ask: Ask, body: Mapping[str, JsonValue], order: Sequence[str], work: _Work
    ) -> Answer:
        limit = self.settings.limit(ask.model)
        waits: list[float] = []
        for name in order:
            if rests := self._rests(name):
                waits.append(rests[0])
                self._tried(work, name, rests[1])
                continue
            most = _most(body, MODELS[name].writes(ask.max_tokens))
            if not self.traces.set_aside(work.asked, most, limit):
                message = "this route's limit for today is reached"
                raise NoAnswerError(message, retry_after=_to_midnight(self.clock()), limit=True)
            started = time.perf_counter()
            try:
                reply = await self.models.ask(
                    name, body, ROUTES[ask.model].patience, work.asked.conversation
                )
            except ModelError as error:
                work.used(name, error.tokens)
                self._rest(name, error)
                waits.append(error.rest)
                seconds = time.perf_counter() - started
                self._tried(work, name, str(error), seconds, aside=most, tokens=error.tokens)
                continue
            work.used(name, reply.tokens)
            work.model = name
            self._tried(work, name, "", reply.seconds, aside=most, tokens=reply.tokens)
            return Answer({**reply.body, "model": MODELS[name].label}, name, reply.text)
        message = "no model answered" if order else "no model is set up"
        raise NoAnswerError(message, retry_after=max(1, min(waits, default=60)))

    def _tried(  # noqa: PLR0913 - one line of the trace
        self,
        work: _Work,
        model: str,
        reason: str,
        seconds: float = 0,
        *,
        aside: int = 0,
        tokens: Tokens = NO_TOKENS,
    ) -> None:
        one = Try(work.asked.id, model, not reason, reason, seconds)
        self.traces.tried(one, aside=aside, used=tokens.total)

    def _rest(self, name: str, error: ModelError) -> None:
        if error.rest:
            who = MODELS[name].allowance if error.whole_allowance else name
            self._resting[who] = (self.clock() + error.rest, str(error))

    def _rests(self, name: str) -> tuple[float, str] | None:
        """How long the model still rests, and why it was sent to rest."""
        both = (self._resting.get(who, (0, "")) for who in (name, MODELS[name].allowance))
        until, why = max(both)
        return (until - self.clock(), why) if until > self.clock() else None
