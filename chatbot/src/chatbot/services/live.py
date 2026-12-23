"""The chatbot on the free host (docs/specs/live-chat.md): everything but the host itself.

live/src/entry.py gives it the host's models and storage. Nothing here loads a search model, so it
can be imported where there is no room for one.
"""

import base64
import json
import logging
import math
import re
import secrets
import struct
import time
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from hashlib import blake2b
from http import HTTPStatus
from operator import mul

import httpx
from pydantic import ValidationError

from chatbot.core.answers import NOT_IN_PAGES
from chatbot.core.hits import Hit, Places
from chatbot.core.keywords import Bm25, word_pieces
from chatbot.core.latin import LatinGeorgian
from chatbot.core.limits import DAY, DemoLimits, network_of
from chatbot.core.passages import Lang, Passage, for_language
from chatbot.core.ranking import best_first, fuse
from chatbot.services.assistant import Answer, Assistant, NotFoundHereError, Search
from chatbot.services.chat_models import (
    NO_THINKING,
    OWN_WORDS,
    PRICES,
    THINKS,
    ChatModel,
    ModelError,
)
from chatbot.services.telling import Ask, Refusal, limit_reached, refusal, told

LOG = logging.getLogger("chatbot")

PER_VISITOR_HOUR = 10
PER_DAY = 300  # about 2,100 of the 10,000 free neurons a day
# The owner's cap for the demo, in dollars a day. The AI Gateway holds it too, but may let a few
# calls past it, and lets all through when it can't read the spend (docs/specs/ai-spend-stop.md).
DOLLARS_A_DAY = 0.30  # the chat's share of the demo's $0.50; the order agent has the rest
_MOST_WRITTEN = 1_000  # tokens, for a call that names no limit
_LETTERS_A_TOKEN = 3  # Georgian takes more tokens than English: counting high is the safe side
# Asked in this order, by the rule and the tables of 22 Dec 2026 (docs/decisions.md).
MODELS = (
    "@cf/thinkingmachines/inkling-2-small",
    "@cf/deepseek-ai/deepseek-v4.1-flash-1214",
    "@cf/google/gemma-4-26b-a4b-it",
)
EMBEDDER = "@cf/baai/bge-m3"
_CANDIDATES = 10
_PASSAGES = 5
# The best meaning score under which the pages have nothing. No practice question with an answer
# scores under 0.44, and some without one reach 0.63: for those the model says so.
REFUSE_BELOW = 0.4
_LARGEST = 8_192  # bytes: 500 letters, each written as its longest escape, and room for the rest
# No neurons left today, or the gateway's daily spending stop reached (docs/specs/ai-spend-stop.md).
_DAY_USED_UP = re.compile(r"4006|2045|Spending limit")

type Vector = Sequence[float]
type Embed = Callable[[str], Vector]
type RunModel = Callable[[str, Mapping[str, object]], Mapping[str, object]]
type Sql = Callable[..., Sequence[Sequence[object]]]


class HostError(ModelError):
    """The host's model failed. The message is the host's own."""

    def __init__(self, reason: str) -> None:
        used_up = bool(_DAY_USED_UP.search(reason))
        super().__init__(
            reason, retry_after=until_the_next_day(datetime.now(UTC)) if used_up else None
        )


def unit(vector: Vector) -> list[float]:
    length = math.sqrt(sum(map(mul, vector, vector))) or 1.0
    return [value / length for value in vector]


def pack_vectors(vectors: Sequence[Vector]) -> str:
    """Half precision, as on this computer: half the size and the same ranking."""
    return base64.b64encode(
        b"".join(struct.pack(f"<{len(vector)}e", *vector) for vector in vectors)
    ).decode()


def unpack_vectors(packed: str, count: int) -> list[Vector]:
    data = base64.b64decode(packed)
    size = len(data) // count
    return [struct.unpack_from(f"<{size // 2}e", data, i * size) for i in range(count)]


def fingerprint(shop: Sequence[Passage]) -> str:
    """Vectors made from other pages than these would send questions to the wrong passage."""
    texts = "\0".join(f"{passage.lang} {passage.searchable}" for passage in shop)
    return blake2b(texts.encode(), digest_size=12).hexdigest()


def live_search(shop: Sequence[Passage], vectors: Sequence[Vector], embed: Embed) -> Search:
    """Keywords and meaning, merged by rank. The score is the meaning's, not a reranker's."""
    languages: tuple[Lang, ...] = ("en", "ka")
    of = {(p.id, p.lang): vector for p, vector in zip(shop, vectors, strict=True)}
    pages = {lang: for_language(shop, lang) for lang in languages}
    keywords = {lang: Bm25([p.searchable for p in pages[lang]], word_pieces) for lang in languages}

    def search(question: str, lang: Lang) -> list[Hit]:
        asked = unit(embed(question))
        likeness = [sum(map(mul, asked, of[p.id, p.lang])) for p in pages[lang]]
        by_words = best_first(keywords[lang].scores(question))[:_CANDIDATES]
        if max(likeness) < REFUSE_BELOW:
            return []
        by_meaning = best_first(likeness)[:_CANDIDATES]
        return [
            Hit(
                pages[lang][i],
                min(max(likeness[i], 0.0), 1.0),
                Places(_place(by_words, i), _place(by_meaning, i)),
            )
            for i in fuse([by_words, by_meaning])[:_PASSAGES]
        ]

    return search


def _place(ranking: Sequence[int], position: int) -> int | None:
    return ranking.index(position) + 1 if position in ranking else None


def until_the_next_day(now: datetime) -> float:
    """The free allowance starts again at midnight UTC."""
    midnight = now.replace(hour=0, minute=0, second=0, microsecond=0) + timedelta(days=1)
    return (midnight - now).total_seconds()


@dataclass(frozen=True, slots=True)
class HostTransport(httpx.BaseTransport):
    """Sends a chat model's request to the host's own models instead of over the network, so the
    checks on what comes back are the ones the chatbot already has."""

    run: RunModel

    def handle_request(self, request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        try:
            result = dict(self.run(body.pop("model"), body))
        except HostError as error:
            LOG.warning("the host's model failed: %s", error)
            if error.retry_after is not None:
                wait = {"Retry-After": str(int(error.retry_after) + 1)}
                return httpx.Response(HTTPStatus.TOO_MANY_REQUESTS, headers=wait)
            return httpx.Response(HTTPStatus.SERVICE_UNAVAILABLE)
        if "choices" not in result:  # some of the host's models answer in its older shape
            result["choices"] = [{"message": {"content": result.get("response")}}]
        return httpx.Response(HTTPStatus.OK, json=result)


def host_models(run: RunModel) -> list[ChatModel]:
    return [
        ChatModel(
            name,
            "https://the-host",
            timeout=12,
            options=OWN_WORDS.get(name, NO_THINKING),
            price=PRICES.get(name),
            thinks=THINKS.get(name, 0),
            transport=HostTransport(run),
        )
        for name in MODELS
    ]


@dataclass(slots=True)
class StoredLimits:
    """The demo's limits, kept in the host's storage: its memory is gone after a quiet minute."""

    sql: Sql
    limits: DemoLimits = field(default_factory=lambda: DemoLimits(PER_VISITOR_HOUR, PER_DAY))
    _key: bytes = b""

    def __post_init__(self) -> None:
        self.sql("CREATE TABLE IF NOT EXISTS asked (visitor TEXT NOT NULL, at REAL NOT NULL)")
        self.sql("CREATE TABLE IF NOT EXISTS secret (one INTEGER PRIMARY KEY, key TEXT NOT NULL)")
        self.sql("INSERT OR IGNORE INTO secret VALUES (1, ?)", secrets.token_hex(16))
        self._key = bytes.fromhex(str(self.sql("SELECT key FROM secret")[0][0]))
        for visitor, at in self.sql("SELECT visitor, at FROM asked ORDER BY at"):
            self.limits.take(str(visitor), float(str(at)))

    def take(self, address: str, now: float) -> float | None:
        visitor = blake2b(network_of(address).encode(), key=self._key).hexdigest()
        wait = self.limits.take(visitor, now)
        if wait is None:
            self.sql("DELETE FROM asked WHERE at <= ?", now - DAY)
            self.sql("INSERT INTO asked VALUES (?, ?)", visitor, now)
        return wait


@dataclass(frozen=True, slots=True)
class Spending:
    """What the demo's models cost today, kept in the host's storage, from the prices we know."""

    sql: Sql

    def __post_init__(self) -> None:
        self.sql("CREATE TABLE IF NOT EXISTS spent (day TEXT PRIMARY KEY, dollars REAL NOT NULL)")

    def today(self, now: float) -> float:
        rows = self.sql("SELECT dollars FROM spent WHERE day = ?", _day(now))
        return float(str(rows[0][0])) if rows else 0.0

    def add(self, now: float, dollars: float) -> None:
        self.sql("DELETE FROM spent WHERE day < ?", _day(now - DAY))
        self.sql(
            "INSERT INTO spent VALUES (?, ?) ON CONFLICT (day) DO UPDATE SET dollars = dollars + ?",
            _day(now),
            dollars,
            dollars,
        )

    def counted(self, run: RunModel, clock: Callable[[], float]) -> RunModel:
        def run_and_count(model: str, body: Mapping[str, object]) -> Mapping[str, object]:
            result: Mapping[str, object] = {}
            try:
                result = run(model, body)
            finally:  # a call that timed out on our side still runs, and is billed, at the host
                self.add(clock(), _cost(model, body, result))
            return result

        return run_and_count


def _day(now: float) -> str:
    return datetime.fromtimestamp(now, UTC).date().isoformat()


def _cost(model: str, body: Mapping[str, object], result: Mapping[str, object]) -> float:
    price = PRICES.get(model)
    if price is None:  # a model without a known price stops the demo rather than run uncounted
        return DOLLARS_A_DAY
    # Without the host's own count: the request's length, and as many words as it may write.
    read: float = len(json.dumps(body, ensure_ascii=False)) / _LETTERS_A_TOKEN
    written: float = float(str(body.get("max_tokens") or _MOST_WRITTEN))
    usage = result.get("usage")
    if isinstance(usage, Mapping):
        read = _count(usage.get("prompt_tokens"), read)
        written = _count(usage.get("completion_tokens"), written)
        # Thinking is charged as writing, and some models count it only in the total.
        written = max(written, _count(usage.get("total_tokens"), 0) - read)
    return (read * price.read + written * price.written) / 1_000_000


def _count(reported: object, otherwise: float) -> float:
    return float(reported) if isinstance(reported, int | float) and reported >= 0 else otherwise


LIGHTS = 30  # the last ones shown on the mountain, from the past day


@dataclass(frozen=True, slots=True)
class Tally:
    """What the live chat did today, for the numbers around the mountain (live-numbers.md). Counts
    and the help page that answered, never a word of the question."""

    sql: Sql

    def __post_init__(self) -> None:
        self.sql(
            "CREATE TABLE IF NOT EXISTS happened (day TEXT, what TEXT, times INTEGER NOT NULL, "
            "PRIMARY KEY (day, what))"
        )
        self.sql(
            "CREATE TABLE IF NOT EXISTS lights (at TEXT NOT NULL, page TEXT, title TEXT, "
            "lang TEXT, score REAL)"
        )

    def count(self, answer: Answer, now: float) -> None:
        if answer.checked.kind == "answer":
            self._add(now, "answered")
            self._light(answer.hits[0], now)
        elif answer.reply and NOT_IN_PAGES not in answer.reply.text:
            self._add(now, "stopped")  # the model wrote something its sources don't hold
        else:
            self._add(now, "answered")  # "I don't know" is an answer, and makes no light

    def today(self, now: float) -> dict[str, object]:
        day = _day(now)
        rows = self.sql("SELECT what, times FROM happened WHERE day = ?", day)
        times = {str(what): int(str(count)) for what, count in rows}
        since = _minute(now - DAY)
        lights = self.sql(
            "SELECT at, page, title, lang, score FROM lights WHERE at > ? ORDER BY at DESC LIMIT ?",
            since,
            LIGHTS,
        )
        return {
            "day": day,
            "answered": times.get("answered", 0),
            "stopped": times.get("stopped", 0),
            "lights": [
                {
                    "page": page,
                    "title": title,
                    "lang": lang,
                    "at": at,
                    "score": score,
                    "refuse_below": REFUSE_BELOW,
                }
                for at, page, title, lang, score in lights
            ],
        }

    def _add(self, now: float, what: str) -> None:
        self.sql("DELETE FROM happened WHERE day < ?", _day(now - DAY))
        self.sql(
            "INSERT INTO happened VALUES (?, ?, 1) "
            "ON CONFLICT (day, what) DO UPDATE SET times = times + 1",
            _day(now),
            what,
        )

    def _light(self, best: Hit, now: float) -> None:
        """Where the page puts a typed question's light: the best passage's page and score. The
        title is the shop's own, in that page's language."""
        self.sql("DELETE FROM lights WHERE at <= ?", _minute(now - DAY))
        source = best.passage
        page = source.id.partition("#")[0]
        at = _minute(now)
        self.sql(
            "INSERT INTO lights VALUES (?, ?, ?, ?, ?)",
            at,
            page,
            source.page,
            source.lang,
            best.score,
        )


def _minute(now: float) -> str:
    return datetime.fromtimestamp(now, UTC).strftime("%Y-%m-%dT%H:%MZ")


@dataclass(frozen=True, slots=True)
class Response:
    status: int
    body: str
    headers: Mapping[str, str]


@dataclass(frozen=True, slots=True)
class LiveChat:
    assistant: Assistant
    limits: StoredLimits
    spending: Spending
    tally: Tally

    def ask(self, body: str, address: str, now: float, *, owner: bool = False) -> Response:
        """The owner's own questions count against the day's dollars only."""
        try:
            asked = Ask.model_validate_json(body)
        except ValidationError:
            return _refused(Refusal(HTTPStatus.UNPROCESSABLE_ENTITY, "not a question"))
        if self.spending.today(now) >= DOLLARS_A_DAY:
            return _refused(limit_reached(until_the_next_day(datetime.fromtimestamp(now, UTC))))
        wait = None if owner else self.limits.take(address, now)
        if wait is not None:
            return _refused(limit_reached(wait))
        started = time.perf_counter()
        try:
            answer = self.assistant.ask(asked.question, without=asked.without)
        except (NotFoundHereError, ModelError) as error:
            LOG.warning("no answer: %s", error)
            return _refused(refusal(error))
        self.tally.count(answer, now)
        reply = told(answer, time.perf_counter() - started, REFUSE_BELOW)
        return Response(HTTPStatus.OK, reply.model_dump_json(), {})

    def numbers(self, now: float) -> str:
        return json.dumps(self.tally.today(now) | {"dollars": round(self.spending.today(now), 4)})


def unwanted(method: str, content_type: str, content_length: str) -> HTTPStatus | None:
    """What is refused before it is read: there is one program for everybody to keep busy. Another
    site's page can't send JSON without asking us first, so it can't use up its visitors' questions.
    """
    if method != "POST":
        return HTTPStatus.METHOD_NOT_ALLOWED
    if content_type.partition(";")[0].strip().lower() != "application/json":
        return HTTPStatus.UNSUPPORTED_MEDIA_TYPE
    if not (content_length.isascii() and content_length.isdigit()):
        return HTTPStatus.LENGTH_REQUIRED
    return HTTPStatus.REQUEST_ENTITY_TOO_LARGE if int(content_length) > _LARGEST else None


def _refused(why: Refusal) -> Response:
    headers = {} if why.retry_after is None else {"Retry-After": str(why.retry_after)}
    return Response(why.status, json.dumps({"detail": why.detail}), headers)


def live_chat(  # noqa: PLR0913 - the host gives five things, and a clock for tests
    shop: Sequence[Passage],
    vectors: Sequence[Vector],
    embed: Embed,
    run: RunModel,
    sql: Sql,
    *,
    clock: Callable[[], float] = time.time,
) -> LiveChat:
    texts = {lang: [p.searchable for p in shop if p.lang == lang] for lang in ("ka", "en")}
    latin = LatinGeorgian(texts["ka"], texts["en"])
    spending = Spending(sql)
    counted = spending.counted(run, clock)

    def embed_and_count(text: str) -> Vector:
        vector = embed(text)
        spending.add(clock(), _cost(EMBEDDER, {"text": [text]}, {}))
        return vector

    search = live_search(shop, vectors, embed_and_count)
    assistant = Assistant(search, host_models(counted), latin)
    return LiveChat(assistant, StoredLimits(sql), spending, Tally(sql))
