"""The agent's own copy of the shop, in one SQLite file. The shop's files are never changed
(ADR 0008); this copy is."""

import json
import sqlite3
from collections.abc import Generator
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path

from agent.services.files import ShopFiles

# One higher whenever a saved order or amount changes its shape. 1: prices in dollars.
_SHAPE = 1
_SCHEMA = """
CREATE TABLE IF NOT EXISTS orders (
  id TEXT PRIMARY KEY, customer TEXT NOT NULL, status TEXT NOT NULL, body TEXT NOT NULL
) STRICT;
CREATE TABLE IF NOT EXISTS returns (
  id INTEGER PRIMARY KEY, order_id TEXT NOT NULL REFERENCES orders, reason TEXT NOT NULL,
  handover TEXT NOT NULL, items TEXT NOT NULL, delivery INTEGER NOT NULL
) STRICT;
CREATE TABLE IF NOT EXISTS refunds (
  id INTEGER PRIMARY KEY, order_id TEXT NOT NULL REFERENCES orders,
  return_id INTEGER UNIQUE REFERENCES returns, conversation TEXT NOT NULL,
  amount INTEGER NOT NULL CHECK (amount > 0), why TEXT NOT NULL, bank_account TEXT,
  status TEXT NOT NULL DEFAULT 'waiting' CHECK (status IN ('waiting', 'paid', 'declined')),
  note TEXT NOT NULL DEFAULT ''
) STRICT;
CREATE TABLE IF NOT EXISTS tickets (
  id INTEGER PRIMARY KEY, conversation TEXT NOT NULL, customer TEXT NOT NULL, topic TEXT NOT NULL,
  summary TEXT NOT NULL
) STRICT;
CREATE TABLE IF NOT EXISTS changes (
  customer TEXT NOT NULL, key TEXT NOT NULL, result TEXT NOT NULL, PRIMARY KEY (customer, key)
) STRICT;
CREATE TABLE IF NOT EXISTS conversations (
  id TEXT PRIMARY KEY, customer TEXT NOT NULL, started TEXT NOT NULL, body TEXT NOT NULL
) STRICT;
CREATE TABLE IF NOT EXISTS said (
  id INTEGER PRIMARY KEY, conversation TEXT NOT NULL, who TEXT NOT NULL, text TEXT NOT NULL
) STRICT;
CREATE TABLE IF NOT EXISTS log (
  id INTEGER PRIMARY KEY, at TEXT NOT NULL, conversation TEXT NOT NULL, who TEXT NOT NULL,
  what TEXT NOT NULL, detail TEXT NOT NULL
) STRICT;
CREATE TRIGGER IF NOT EXISTS log_keeps_lines BEFORE DELETE ON log
  BEGIN SELECT RAISE(ABORT, 'the log is never deleted from'); END;
CREATE TRIGGER IF NOT EXISTS log_never_changes BEFORE UPDATE ON log
  BEGIN SELECT RAISE(ABORT, 'the log is never changed'); END;
"""


class Database:
    def __init__(self, path: Path) -> None:
        self.path = path

    def fill(self, shop: ShopFiles) -> None:
        """Safe to repeat: orders that are already there keep what happened to them."""
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self._open() as db:
            db.execute("PRAGMA journal_mode = WAL")
            db.executescript(_SCHEMA)
            db.execute(f"PRAGMA user_version = {_SHAPE}")
        with self.change() as db:
            db.executemany(
                "INSERT OR IGNORE INTO orders VALUES (?, ?, ?, ?)",
                [(o.id, o.customer, o.status, o.model_dump_json()) for o in shop.orders.orders],
            )

    def is_current(self) -> bool:
        with self._open() as db:
            shape: int = db.execute("PRAGMA user_version").fetchone()[0]
        return shape == _SHAPE

    @contextmanager
    def change(self) -> Generator[sqlite3.Connection]:
        """Everything inside happens, or none of it. Two changes never run at the same time."""
        with self._open() as db:
            db.execute("BEGIN IMMEDIATE")
            try:
                yield db
            except BaseException:
                db.execute("ROLLBACK")
                raise
            db.execute("COMMIT")

    def whole(self) -> bytes:
        """The file as it stands, with what waits in the write-ahead log moved into it first: to
        keep a copy somewhere else."""
        with self._open() as db:
            db.execute("PRAGMA wal_checkpoint(TRUNCATE)")
        return self.path.read_bytes()

    @contextmanager
    def read(self) -> Generator[sqlite3.Connection]:
        with self._open() as db:
            yield db

    @contextmanager
    def _open(self) -> Generator[sqlite3.Connection]:
        db = sqlite3.connect(self.path, timeout=10, autocommit=True)
        db.row_factory = sqlite3.Row
        try:
            db.execute("PRAGMA foreign_keys = ON")
            # With WAL this survives a crash of the program. A power cut may lose the last second.
            db.execute("PRAGMA synchronous = NORMAL")
            yield db
        finally:
            db.close()


def write_log(
    db: sqlite3.Connection, conversation: str, who: str, what: str, detail: object = None
) -> None:
    now = datetime.now(UTC).isoformat(timespec="milliseconds")
    line = (now, conversation, who, what, json.dumps(detail or {}, ensure_ascii=False))
    db.execute("INSERT INTO log (at, conversation, who, what, detail) VALUES (?, ?, ?, ?, ?)", line)
