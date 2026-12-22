"""One chat: what the model sees, what the customer sees, and what waits for the customer."""

import secrets
import sqlite3
from typing import Literal

from pydantic import BaseModel, JsonValue

from agent.core.shop import Lang
from agent.services.database import Database, write_log

Speaker = Literal["customer", "agent", "shop"]


class Waiting(BaseModel):
    """A change the customer has to confirm."""

    call_id: str
    key: str
    name: str
    arguments: dict[str, JsonValue]
    question: str
    agreed: bool = False  # the customer said yes to exactly this question


class Conversation(BaseModel):
    id: str
    customer: str
    lang: Lang
    state: Literal["ready", "working", "failed"] = "ready"
    turn: int = 0
    waiting: Waiting | None = None
    model: str = ""  # who answered last
    # What the models see: marks instead of personal data. What they stand for never leaves here.
    messages: list[dict[str, JsonValue]] = []
    marks: dict[str, str] = {}


def new_conversation(database: Database, customer: str, lang: Lang) -> Conversation:
    talk = Conversation(id=secrets.token_hex(4), customer=customer, lang=lang)
    with database.change() as db:
        db.execute(
            "INSERT INTO conversations VALUES (?, ?, datetime('now'), ?)",
            (talk.id, customer, talk.model_dump_json()),
        )
    return talk


def load(database: Database, conversation: str) -> Conversation:
    with database.read() as db:
        row = db.execute("SELECT body FROM conversations WHERE id = ?", (conversation,)).fetchone()
    if row is None:
        message = "there is no such conversation"
        raise LookupError(message)
    return Conversation.model_validate_json(row["body"])


def start_turn(db: sqlite3.Connection, talk: Conversation) -> bool:
    """False when something else took this turn first: a second tab, or a double press."""
    before = talk.turn
    talk.turn += 1
    talk.state = "working"
    done = db.execute(
        "UPDATE conversations SET body = ? WHERE id = ? AND json_extract(body, '$.turn') = ?",
        (talk.model_dump_json(), talk.id, before),
    )
    return done.rowcount == 1


def save(db: sqlite3.Connection, talk: Conversation) -> None:
    db.execute("UPDATE conversations SET body = ? WHERE id = ?", (talk.model_dump_json(), talk.id))


def say(db: sqlite3.Connection, conversation: str, who: Speaker, text: str) -> None:
    db.execute(
        "INSERT INTO said (conversation, who, text) VALUES (?, ?, ?)", (conversation, who, text)
    )


def everything_said(database: Database, conversation: str) -> list[dict[str, str]]:
    return _rows(
        database, "SELECT who, text FROM said WHERE conversation = ? ORDER BY id", conversation
    )


def log_lines(database: Database, conversation: str) -> list[dict[str, str]]:
    query = "SELECT at, who, what, detail FROM log WHERE conversation = ? ORDER BY id"
    return _rows(database, query, conversation)


def _rows(database: Database, query: str, conversation: str) -> list[dict[str, str]]:
    with database.read() as db:
        return [dict(row) for row in db.execute(query, (conversation,))]


def free_stuck(database: Database) -> None:
    """The program stopped in the middle of a message: say so, and let it be sent again."""
    with database.change() as db:
        for row in db.execute("SELECT body FROM conversations").fetchall():
            talk = Conversation.model_validate_json(row["body"])
            if talk.state == "working":
                talk.state = "failed"
                save(db, talk)
                why = {"why": "the program stopped half-way"}
                write_log(db, talk.id, "system", "message failed", why)
