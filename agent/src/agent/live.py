"""The order agent on the free host: one visit's page and the demo's limits
(docs/specs/live-agent.md). The host's own side is agent/live/src/entry.py; what decides is here.
"""

import ipaddress
import json
import re
import secrets
import shutil
from collections import Counter
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta, timezone
from hashlib import blake2b
from http import HTTPStatus
from pathlib import Path
from urllib.parse import unquote

from starlette.types import ASGIApp, Receive, Scope, Send

from agent.evals.playing import in_memory
from agent.services.database import Database
from agent.services.files import load_shop
from agent.services.host import DOLLARS_A_DAY, RunModel, host_models, until_tomorrow
from agent.services.loop import MADE_UP
from agent.services.runner import Agent
from agent.services.visits import Visits
from agent.web.app import create_app

PER_VISITOR_HOUR = 6  # messages, confirmations and "try again" together
NEW_VISITS_A_DAY = 100
OWNER_VISITS_A_DAY = 1_000  # each one is a stored copy of the shop, and costs no dollars
NEW_VISITS_AN_HOUR = 5  # for one visitor: a reload starts a new visit
_HOUR, _DAY = 3_600, 86_400
_ASKS_THE_MODEL = re.compile(r"/api/chats/[\w-]+/(messages|confirm|again)")

_TBILISI = timezone(timedelta(hours=4))
_DATE = re.compile(r"\b\d{4}-\d{2}-\d{2}\b")
_WITH_DATES = ("orders.json", "codes.json")

type Sql = Callable[..., Sequence[Sequence[object]]]


def visit_page(store: Path, folder: Path, run: RunModel) -> ASGIApp:
    """The agent's own page for one visit, whose copy of the shop is the one file in `folder`.
    Its tools run in the same program, its models are the host's.

    Made once each time the host wakes the visit: a message that was being answered when it last
    stopped is marked failed then, and can be sent again. The host starts and stops a page around
    every request, which would do the same to the message being answered now, so the page here
    has no start and stop of its own."""
    shop = load_shop(store)
    visits = Visits(folder, shop, keep_days=1)
    visits.free_stuck()
    agent = Agent(host_models(run), shop, store, server=in_memory)
    # The host passes on only what the site's Worker sent, so the name in the address is its own.
    page = create_app(agent, visits, hosts=["*"])

    async def without_start_and_stop(scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "lifespan":
            await page(scope, receive, send)
            return
        while True:  # says yes to the host's start and stop, and does nothing
            asked = (await receive())["type"]
            await send({"type": f"{asked}.complete"})
            if asked == "lifespan.shutdown":
                return

    return without_start_and_stop


_STOPPED = ("repeated call refused", "limit reached", "reply held back")


def happened(database: Database, after: int) -> tuple[int, Counter[str]]:
    """What a visit's log says happened since line `after`, for the numbers around the mountain
    (live-numbers.md): the agent's answers, the refunds paid, and what its checks stopped. Only
    counts leave the visit. Returns the last line read too."""
    with database.read() as db:
        lines = db.execute(
            "SELECT id, what, detail FROM log WHERE id > ? ORDER BY id", (after,)
        ).fetchall()
    counts: Counter[str] = Counter()
    for _, what, detail in lines:
        if what == "answered":
            counts["answered"] += 1
        elif what == "refund paid":
            counts["refunds"] += 1
        elif what == "limit reached" and json.loads(detail).get("limit") == MADE_UP:
            continue  # the replies held back before it are counted already
        elif what in _STOPPED or (what.startswith("used ") and _refused(json.loads(detail))):
            counts["stopped"] += 1
    return (lines[-1][0] if lines else after), counts


def _refused(detail: dict[str, object]) -> bool:
    """A tool that said no because of the shop's rules. The customer's own no is not a stop, and
    nor is a tool that broke."""
    said_no = "said no" in str(detail.get("result"))
    return detail.get("failed") is True and detail.get("broke") is not True and not said_no


@dataclass(frozen=True, slots=True)
class Refused:
    status: int
    detail: str
    retry_after: int


class Gate:
    """The demo's limits and the day's spend, for every visit together, in the host's storage."""

    def __init__(self, sql: Sql) -> None:
        self.sql = sql
        sql("CREATE TABLE IF NOT EXISTS taken (what TEXT NOT NULL, who TEXT NOT NULL, at REAL)")
        sql("CREATE TABLE IF NOT EXISTS spent (day TEXT PRIMARY KEY, dollars REAL NOT NULL)")
        sql(
            "CREATE TABLE IF NOT EXISTS happened (day TEXT, what TEXT, times INTEGER NOT NULL, "
            "PRIMARY KEY (day, what))"
        )
        sql("CREATE TABLE IF NOT EXISTS secret (one INTEGER PRIMARY KEY, key TEXT NOT NULL)")
        sql("INSERT OR IGNORE INTO secret VALUES (1, ?)", secrets.token_hex(16))
        self._key = bytes.fromhex(str(sql("SELECT key FROM secret")[0][0]))

    def take(
        self, method: str, path: str, address: str, now: float, *, owner: bool = False
    ) -> Refused | None:
        """Counts what makes the models work, before any of it starts; lets the rest through. The
        owner has no hourly limit, and takes nothing from what visitors have."""
        if method != "POST":
            return None
        path = unquote(path)  # the page behind reads the path decoded, and so must the count
        if path != "/api/visits" and not _ASKS_THE_MODEL.fullmatch(path):
            return None
        if self.spent(now) >= DOLLARS_A_DAY:
            return _limit(until_tomorrow(now))
        if owner:
            starts = path == "/api/visits"
            return self._take("visit", "owner", OWNER_VISITS_A_DAY, _DAY, now) if starts else None
        if path == "/api/visits":
            return self._take("visit", self._who(address), NEW_VISITS_AN_HOUR, _HOUR, now) or (
                self._take("visit", "", NEW_VISITS_A_DAY, _DAY, now)
            )
        return self._take("message", self._who(address), PER_VISITOR_HOUR, _HOUR, now)

    def spend(self, now: float, dollars: float) -> None:
        self.sql("DELETE FROM spent WHERE day < ?", _day(now - _DAY))
        self.sql(
            "INSERT INTO spent VALUES (?, ?) ON CONFLICT (day) DO UPDATE SET dollars = dollars + ?",
            _day(now),
            dollars,
            dollars,
        )

    def count(self, counts: Counter[str], now: float) -> None:
        self.sql("DELETE FROM happened WHERE day < ?", _day(now - _DAY))
        for what, times in counts.items():
            self.sql(
                "INSERT INTO happened VALUES (?, ?, ?) "
                "ON CONFLICT (day, what) DO UPDATE SET times = times + ?",
                _day(now),
                what,
                times,
                times,
            )

    def today(self, now: float) -> dict[str, object]:
        rows = self.sql("SELECT what, times FROM happened WHERE day = ?", _day(now))
        times = {str(what): int(str(count)) for what, count in rows}
        return {
            "day": _day(now),
            **{what: times.get(what, 0) for what in ("answered", "refunds", "stopped")},
            "dollars": round(self.spent(now), 4),
        }

    def spent(self, now: float) -> float:
        rows = self.sql("SELECT dollars FROM spent WHERE day = ?", _day(now))
        return float(str(rows[0][0])) if rows else 0.0

    def _take(self, what: str, who: str, most: int, window: int, now: float) -> Refused | None:
        self.sql("DELETE FROM taken WHERE at <= ?", now - _DAY)
        rows = self.sql(
            "SELECT at FROM taken WHERE what = ? AND who = ? AND at > ? ORDER BY at",
            what,
            who,
            now - window,
        )
        if len(rows) >= most:
            return _limit(float(str(rows[0][0])) + window - now)
        self.sql("INSERT INTO taken VALUES (?, ?, ?)", what, who, now)
        return None

    def _who(self, address: str) -> str:
        return blake2b(_network(address).encode(), key=self._key).hexdigest()


def _limit(wait: float) -> Refused:
    return Refused(HTTPStatus.TOO_MANY_REQUESTS, "demo limit reached", int(wait) + 1)


def _day(now: float) -> str:
    return datetime.fromtimestamp(now, UTC).date().isoformat()


def _network(address: str) -> str:
    """Who counts as one visitor. A home has every IPv6 address behind its first 64 bits."""
    try:
        ip = ipaddress.ip_address(address)
    except ValueError:
        return address
    if isinstance(ip, ipaddress.IPv4Address):
        return str(ip)
    return str(ip.ipv4_mapped or ipaddress.ip_network((ip, 64), strict=False))


SHOP_FILES = ("codes", "customers", "orders", "products", "reviews")
_HERE = Path(__file__).parent


def shop_files(store: Path) -> dict[str, str]:
    """What the agent reads from the shop's folder: the data, and the help pages for its library."""
    files = {f"{name}.json": (store / f"{name}.json").read_text() for name in SHOP_FILES}
    for page in sorted((store / "docs").glob("*/*.md")):
        files[page.relative_to(store).as_posix()] = page.read_text()
    return files


def open_shop(files: Mapping[str, str], folder: Path, now: float) -> Path:
    """Writes the shop's files as they are on this day in Tbilisi, and says where. The files are
    written for one fixed day; here every order and promo code moves along with the calendar, so an
    order made today is still made today next year. Each day has its own folder, because a visit
    that began before midnight goes on reading the one it began with."""
    today = datetime.fromtimestamp(now, _TBILISI).date()
    store = folder / today.isoformat()
    if (store / "brand").exists():  # made last, so everything else is there
        return store
    later = today - date.fromisoformat(json.loads(files["orders.json"])["today"])

    def move(found: re.Match[str]) -> str:
        return (date.fromisoformat(found.group()) + later).isoformat()

    for name, text in files.items():
        path = store / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(_DATE.sub(move, text) if name in _WITH_DATES else text)
    (store / "brand").mkdir()  # the page needs the folder, and the site has the pictures
    return store


def pack(to: Path = _HERE.parents[1] / "live" / "src") -> None:
    """Gathers what the host runs into live/src/: `uv run python -m agent.live`. The program there
    is this one's own files, copied, so there is no second agent to keep right."""
    shutil.rmtree(to / "agent", ignore_errors=True)
    # The page's own files stay behind: visitors see the site's page, not this one.
    shutil.copytree(_HERE, to / "agent", ignore=shutil.ignore_patterns("__pycache__", "static"))
    # An empty folder isn't uploaded, and the page needs it to be there.
    (to / "agent" / "web" / "static").mkdir()
    (to / "agent" / "web" / "static" / "here.txt").write_text("The page is the site's.\n")
    files = shop_files(_HERE.parents[2] / "store")
    (to / "store_files.py").write_text(f"FILES = {files!r}\n", encoding="utf-8")


if __name__ == "__main__":
    pack()
