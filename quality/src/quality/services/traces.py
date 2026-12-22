"""What each request did and cost. There is no column for a text, and there must never be one."""

import sqlite3
from collections.abc import Generator, Sequence
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal

from quality.core.catalog import NO_TOKENS, Tokens
from quality.core.routes import Lang, Limit, RouteName

KEEP_DAYS = 90
_DAY = 86_400.0
_STOPPED = "the program stopped in the middle"
_NOT_JUDGED = "the program stopped before the judge read it"

type Kind = Literal["answer", "unknown", "failed"]
type CacheHit = Literal["", "exact", "near"]

_TABLES = """
CREATE TABLE IF NOT EXISTS requests (
  id TEXT PRIMARY KEY, at REAL NOT NULL, day TEXT NOT NULL, conversation TEXT NOT NULL,
  route TEXT NOT NULL, step TEXT NOT NULL, lang TEXT,
  state TEXT NOT NULL CHECK (state IN ('open', 'done', 'failed', 'refused')),
  cache TEXT NOT NULL DEFAULT '', wanted TEXT, model TEXT,
  read INTEGER NOT NULL DEFAULT 0, wrote INTEGER NOT NULL DEFAULT 0,
  reused INTEGER NOT NULL DEFAULT 0,
  counted INTEGER NOT NULL DEFAULT 0,  -- tokens towards the day's limit, set aside or used
  asked INTEGER NOT NULL DEFAULT 0,    -- 1 once it counts towards the day's requests
  dollars REAL NOT NULL DEFAULT 0, saved REAL NOT NULL DEFAULT 0,
  seconds REAL, reason TEXT NOT NULL DEFAULT ''
) STRICT;
CREATE INDEX IF NOT EXISTS requests_day ON requests (day, route);
CREATE INDEX IF NOT EXISTS requests_at ON requests (at);
CREATE TABLE IF NOT EXISTS tries (
  request TEXT NOT NULL REFERENCES requests ON DELETE CASCADE, n INTEGER NOT NULL,
  model TEXT NOT NULL, ok INTEGER NOT NULL, reason TEXT NOT NULL, seconds REAL NOT NULL,
  PRIMARY KEY (request, n)
) STRICT;
CREATE TABLE IF NOT EXISTS outcomes (
  id TEXT PRIMARY KEY, at REAL NOT NULL, conversation TEXT NOT NULL, route TEXT NOT NULL,
  lang TEXT, kind TEXT NOT NULL CHECK (kind IN ('answer', 'unknown', 'failed')),
  state TEXT NOT NULL CHECK (state IN ('waiting', 'judged', 'not judged', 'nothing to judge')),
  backed INTEGER, judge TEXT, reason TEXT NOT NULL DEFAULT ''
) STRICT;
CREATE INDEX IF NOT EXISTS outcomes_at ON outcomes (at);
"""


@dataclass(frozen=True, slots=True)
class Asked:
    id: str
    at: float
    conversation: str
    route: RouteName
    step: str
    lang: Lang | None


@dataclass(frozen=True, slots=True)
class Request(Asked):
    state: str
    cache: CacheHit
    wanted: str | None
    model: str | None
    tokens: Tokens
    dollars: float
    saved: float
    seconds: float | None
    reason: str

    @property
    def fell_back(self) -> bool:
        return bool(self.model and not self.cache and self.model != self.wanted)


@dataclass(frozen=True, slots=True)
class Try:
    request: str
    model: str
    ok: bool
    reason: str
    seconds: float


@dataclass(frozen=True, slots=True)
class Outcome:
    id: str
    at: float
    conversation: str
    route: RouteName
    lang: Lang | None
    kind: Kind
    state: str = "waiting"
    backed: bool | None = None
    judge: str | None = None
    reason: str = ""


@dataclass(frozen=True, slots=True)
class Ending:
    state: Literal["done", "failed", "refused"]
    seconds: float
    model: str | None = None
    wanted: str | None = None
    cache: CacheHit = ""
    tokens: Tokens = NO_TOKENS
    dollars: float = 0
    saved: float = 0
    reason: str = ""


def day_of(at: float) -> str:
    return datetime.fromtimestamp(at, UTC).date().isoformat()


class Traces:
    def __init__(self, path: Path | str) -> None:
        if isinstance(path, Path):
            path.parent.mkdir(parents=True, exist_ok=True)
        # One connection, used only from the event loop. Tests build it in another thread.
        self._db = sqlite3.connect(path, isolation_level=None, check_same_thread=False)
        self._db.row_factory = sqlite3.Row
        self._db.execute("PRAGMA journal_mode = WAL")
        self._db.execute("PRAGMA foreign_keys = ON")
        self._db.executescript(_TABLES)

    def close(self) -> None:
        self._db.close()

    @contextmanager
    def _change(self) -> Generator[sqlite3.Connection]:
        self._db.execute("BEGIN IMMEDIATE")
        try:
            yield self._db
        except BaseException:
            self._db.execute("ROLLBACK")
            raise
        self._db.execute("COMMIT")

    def tidy(self, now: float) -> None:
        """At the start: nothing stays half-done, and nothing is kept longer than promised."""
        with self._change() as db:
            db.execute(
                "UPDATE requests SET state = 'failed', reason = ? WHERE state = 'open'", (_STOPPED,)
            )
            db.execute(
                "UPDATE outcomes SET state = 'not judged', reason = ? WHERE state = 'waiting'",
                (_NOT_JUDGED,),
            )
            old = (now - KEEP_DAYS * _DAY,)
            db.execute("DELETE FROM requests WHERE at < ?", old)
            db.execute("DELETE FROM outcomes WHERE at < ?", old)

    def begin(self, asked: Asked) -> None:
        with self._change() as db:
            db.execute(
                "INSERT INTO requests (id, at, day, conversation, route, step, lang, state)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, 'open')",
                (
                    asked.id,
                    asked.at,
                    day_of(asked.at),
                    asked.conversation,
                    asked.route,
                    asked.step,
                    asked.lang,
                ),
            )

    def set_aside(self, asked: Asked, tokens: int, limit: Limit) -> bool:
        """Takes the most this try can use out of the day's allowance, or says there's no room."""
        with self._change() as db:
            row = db.execute(
                "SELECT coalesce(sum(asked), 0) AS requests, coalesce(sum(counted), 0) AS tokens"
                " FROM requests WHERE day = ? AND route = ? AND id != ?",
                (day_of(asked.at), asked.route, asked.id),
            ).fetchone()
            mine = db.execute("SELECT counted FROM requests WHERE id = ?", (asked.id,)).fetchone()
            whole = row["tokens"] + mine["counted"] + tokens
            if row["requests"] >= limit.requests or whole > limit.tokens:
                return False
            db.execute(
                "UPDATE requests SET asked = 1, counted = counted + ? WHERE id = ?",
                (tokens, asked.id),
            )
            return True

    def tried(self, one: Try, *, aside: int, used: int) -> None:
        with self._change() as db:
            db.execute(
                "INSERT INTO tries (request, n, model, ok, reason, seconds) VALUES"
                " (?, (SELECT count(*) + 1 FROM tries WHERE request = ?), ?, ?, ?, ?)",
                (one.request, one.request, one.model, one.ok, one.reason, one.seconds),
            )
            db.execute(
                "UPDATE requests SET counted = counted - ? + ? WHERE id = ?",
                (aside, used, one.request),
            )

    def end(self, request: str, ending: Ending) -> None:
        with self._change() as db:
            db.execute(
                "UPDATE requests SET state = ?, seconds = ?, model = ?, wanted = ?, cache = ?,"
                " read = ?, wrote = ?, reused = ?, dollars = ?, saved = ?, reason = ?"
                " WHERE id = ?",
                (
                    ending.state,
                    ending.seconds,
                    ending.model,
                    ending.wanted,
                    ending.cache,
                    ending.tokens.read,
                    ending.tokens.wrote,
                    ending.tokens.reused,
                    ending.dollars,
                    ending.saved,
                    ending.reason,
                    request,
                ),
            )

    def add_outcome(self, one: Outcome) -> bool:
        """False when this outcome is here already: a part may send it twice."""
        with self._change() as db:
            done = db.execute(
                "INSERT OR IGNORE INTO outcomes (id, at, conversation, route, lang, kind, state)"
                " VALUES (?, ?, ?, ?, ?, ?, ?)",
                (one.id, one.at, one.conversation, one.route, one.lang, one.kind, one.state),
            )
            return done.rowcount == 1

    def judged(self, outcome: str, *, backed: bool | None, judge: str | None, reason: str) -> None:
        state = "not judged" if backed is None else "judged"
        with self._change() as db:
            db.execute(
                "UPDATE outcomes SET state = ?, backed = ?, judge = ?, reason = ? WHERE id = ?",
                (state, backed, judge, reason, outcome),
            )

    def requests(self, since: float) -> Sequence[Request]:
        rows = self._db.execute("SELECT * FROM requests WHERE at >= ? ORDER BY at", (since,))
        return [
            Request(
                id=row["id"],
                at=row["at"],
                conversation=row["conversation"],
                route=row["route"],
                step=row["step"],
                lang=row["lang"],
                state=row["state"],
                cache=row["cache"],
                wanted=row["wanted"],
                model=row["model"],
                tokens=Tokens(row["read"], row["wrote"], row["reused"]),
                dollars=row["dollars"],
                saved=row["saved"],
                seconds=row["seconds"],
                reason=row["reason"],
            )
            for row in rows
        ]

    def tries(self, since: float) -> Sequence[Try]:
        rows = self._db.execute(
            "SELECT tries.* FROM tries JOIN requests ON requests.id = request"
            " WHERE at >= ? ORDER BY at, n",
            (since,),
        )
        return [
            Try(row["request"], row["model"], bool(row["ok"]), row["reason"], row["seconds"])
            for row in rows
        ]

    def outcomes(self, since: float) -> Sequence[Outcome]:
        rows = self._db.execute("SELECT * FROM outcomes WHERE at >= ? ORDER BY at", (since,))
        return [
            Outcome(
                id=row["id"],
                at=row["at"],
                conversation=row["conversation"],
                route=row["route"],
                lang=row["lang"],
                kind=row["kind"],
                state=row["state"],
                backed=None if row["backed"] is None else bool(row["backed"]),
                judge=row["judge"],
                reason=row["reason"],
            )
            for row in rows
        ]
