"""The only code that pays a refund. A lint rule lets nothing but the support desk's page use it
(pyproject.toml), so no model and no tool can reach it."""

from agent.core.shop import Lang, dollars
from agent.core.wording import refund_decided
from agent.services.conversations import Conversation, say
from agent.services.database import Database, write_log
from agent.services.files import ShopFiles


class AlreadyDecidedError(Exception):
    """Somebody pressed first, or there is no such refund."""


def refunds(database: Database, shop: ShopFiles, lang: Lang) -> list[dict[str, object]]:
    """What the desk sees, the ones that wait for a decision first."""
    query = """
        SELECT refunds.id, order_id, orders.customer, amount, why, refunds.status, note,
            bank_account
        FROM refunds JOIN orders ON orders.id = refunds.order_id
        ORDER BY refunds.status != 'waiting', refunds.id DESC"""
    with database.read() as db:
        rows = db.execute(query).fetchall()
    return [
        {
            "id": row["id"],
            "order": row["order_id"],
            "customer": shop.customers[row["customer"]].name.in_(lang),
            "amount": dollars(row["amount"]),
            "why": row["why"],
            "account": row["bank_account"],
            "status": row["status"],
            "note": row["note"],
        }
        for row in rows
    ]


def tickets(database: Database) -> list[dict[str, object]]:
    with database.read() as db:
        rows = db.execute("SELECT id, topic, summary FROM tickets ORDER BY id DESC")
        return [dict(row) for row in rows]


def decide_refund(database: Database, refund_id: int, *, approve: bool, note: str) -> None:
    """Pays or declines a waiting refund, once, and tells the customer in the same step. Paying is
    pretend: this shop has no bank."""
    with database.change() as db:
        row = db.execute(
            "UPDATE refunds SET status = ?, note = ? WHERE id = ? AND status = 'waiting' "
            "RETURNING conversation, order_id, amount, status",
            ("paid" if approve else "declined", note, refund_id),
        ).fetchone()
        if row is None:
            message = f"refund {refund_id} is not waiting for a decision"
            raise AlreadyDecidedError(message)
        detail = {"refund": refund_id, "order": row["order_id"], "cents": row["amount"]}
        write_log(db, row["conversation"], "desk", f"refund {row['status']}", detail)
        chat = db.execute(
            "SELECT body FROM conversations WHERE id = ?", (row["conversation"],)
        ).fetchone()
        if chat:  # a return made from another MCP client has no chat
            lang = Conversation.model_validate_json(chat["body"]).lang
            words = refund_decided(row["amount"], note, lang, paid=approve)
            say(db, row["conversation"], "shop", words)
