"""The free host's side of the live order agent: its models, its storage and its requests.

Everything that decides something is in agent/src/agent/live.py, which has the tests.
"""

import asyncio
import hashlib
import json
import logging
import re
import secrets
import shutil
import time
from collections import Counter
from pathlib import Path
from urllib.parse import unquote

import anyio.to_thread


async def _here(work, *args, **_):  # the host has no threads, and the tools are quick
    return work(*args)


anyio.to_thread.run_sync = _here

from js import JSON, URL, Object, Request
from pyodide.ffi import JsException, JsProxy, to_js
from store_files import FILES
from workers import (
    DurableObject,
    Response,
    WorkerEntrypoint,
    asgi,
)

from agent.live import SHOP_FILES, happened, open_shop, visit_page
from agent.live import Gate as Limits
from agent.services.database import Database
from agent.services.files import load_shop
from agent.services.host import GATEWAY_ID, HostError, cost

LOG = logging.getLogger("agent")
STORES = Path("/tmp/store")
VISITS = Path("/tmp/visits")
assert {f"{name}.json" for name in SHOP_FILES} <= set(FILES)


def _shop(began):
    """Written when the program runs: what it writes while loading isn't kept."""
    return open_shop(FILES, STORES, began)


# Made for each call: the host refuses to start with a JS object made while loading.
_THROUGH_GATEWAY = json.dumps({"gateway": {"id": GATEWAY_ID, "skipCache": True}})
_USED_UP = re.compile(r"4006|2045|Spending limit")
_VISIT = re.compile(r"[\w-]{22}")
PATIENCE = 30  # seconds for one model call
A_DAY_MS = 86_400_000
_PIECE = 1_000_000  # bytes: one stored value may hold 2 MB
_LARGEST = 8_192  # bytes in one request


def _json(status, body, headers=None):
    sent = {"Content-Type": "application/json", "Cache-Control": "no-store"} | (headers or {})
    return Response(json.dumps(body), status=status, headers=sent)


class Gate(DurableObject):
    """One for everybody, so that the limits and the day's spend are counted in one place."""

    def __init__(self, ctx, env):
        super().__init__(ctx, env)
        self.limits = Limits(self._sql)

    async def take(self, method, path, address, owner):
        refused = self.limits.take(method, path, address, time.time(), owner=owner)
        return "" if refused is None else json.dumps([refused.retry_after])

    async def spend(self, dollars):
        self.limits.spend(time.time(), dollars)

    async def count(self, counts):
        self.limits.count(Counter(json.loads(counts)), time.time())

    async def today(self):
        return json.dumps(self.limits.today(time.time()))

    def _sql(self, query, *values):
        return [list(row) for row in self.ctx.storage.sql.exec(query, *values).raw().toArray()]


class Visit(DurableObject):
    """One for each visit: its own copy of the shop, for a day."""

    def __init__(self, ctx, env):
        super().__init__(ctx, env)
        self.page = None
        self.saved = b""

    async def start(self, visit):
        self._file(visit).parent.mkdir(parents=True, exist_ok=True)
        began = time.time()
        Database(self._file(visit)).fill(load_shop(_shop(began)))
        await self.ctx.storage.put("began", began)
        await self.ctx.storage.put("visit", visit)
        await self._save(visit)
        await self.ctx.storage.setAlarm(time.time() * 1000 + A_DAY_MS)

    async def fetch(self, request):
        visit = request.headers.get("x-visit") or ""
        if URL.new(request.url).pathname == "/api/people":
            visit = "people"  # the list of customers needs no copy of the shop
            self._file(visit).parent.mkdir(parents=True, exist_ok=True)
        elif not self._file(visit).exists() and not await self._restore(visit):
            return _json(410, {"detail": "this visit has ended"})
        # A visit woken after midnight goes on in the day its orders were dated for. Asked before
        # looking at the page: nothing may wait in between, or two requests would make two pages.
        began = await self.ctx.storage.get("began") or time.time()
        if self.page is None:
            self.page = visit_page(_shop(began), self._file(visit).parent, self._run)
        answer = await asgi.fetch(self.page, request, self.env)
        if visit != "people":
            await self._save(visit)
            await self._count(visit)
        return answer

    async def _count(self, visit):
        """Only counts leave the visit, for the numbers around the mountain."""
        # The mark moves before the gate is asked: another request may come in while it answers,
        # and it must not count the same lines. A failed call loses them; never counts them twice.
        counted = await self.ctx.storage.get("counted") or 0
        last, counts = happened(Database(self._file(visit)), counted)
        if last == counted:
            return
        await self.ctx.storage.put("counted", last)
        try:
            await self._gate().count(json.dumps(counts))
        except JsException:
            LOG.warning("lines %s to %s weren't counted", counted, last, exc_info=True)

    def _gate(self):
        return self.env.GATE.get(self.env.GATE.idFromName("everybody"))

    async def alarm(self):
        visit = await self.ctx.storage.get("visit")
        await self.ctx.storage.deleteAll()
        if visit:
            shutil.rmtree(self._file(visit).parent, ignore_errors=True)
        self.page = None

    async def _run(self, model, body):
        result = {}
        try:
            call = self.env.AI.run(
                model, JSON.parse(json.dumps(dict(body))), JSON.parse(_THROUGH_GATEWAY)
            )
            result = await asyncio.wait_for(call, PATIENCE)
            # Some versions of the host hand back a Python dict here, others a JS object.
            result = json.loads(JSON.stringify(result)) if isinstance(result, JsProxy) else result
        except TimeoutError as error:
            message = f"{model}: no reply in {PATIENCE} seconds"
            raise HostError(message) from error
        except JsException as error:
            raise HostError(str(error), used_up=bool(_USED_UP.search(str(error)))) from error
        finally:  # a call that ran out of patience here still runs, and is paid for, at the host
            await self._spend(cost(model, body, result))
        return result

    async def _spend(self, dollars):
        try:
            await self._gate().spend(dollars)
        except JsException as error:  # the model's own answer or failure matters more
            LOG.warning("a spend of %.6f dollars was not counted: %s", dollars, error)

    async def _save(self, visit):
        data = Database(self._file(visit)).whole()
        changed = hashlib.blake2b(data).digest()
        if changed == self.saved:  # the page asks every second while the agent works
            return
        pieces = [data[at : at + _PIECE] for at in range(0, len(data), _PIECE)]
        stored = {f"db{place}": to_js(piece) for place, piece in enumerate(pieces)}
        everything = stored | {"pieces": len(pieces)}
        await self.ctx.storage.put(to_js(everything, dict_converter=Object.fromEntries))
        self.saved = changed

    async def _restore(self, visit):
        if not _VISIT.fullmatch(visit) or await self.ctx.storage.get("visit") != visit:
            return False
        pieces = await self.ctx.storage.get("pieces")
        data = b"".join(
            [(await self.ctx.storage.get(f"db{place}")).to_bytes() for place in range(pieces)]
        )
        self._file(visit).parent.mkdir(parents=True, exist_ok=True)
        self._file(visit).write_bytes(data)
        self.saved = hashlib.blake2b(data).digest()
        return True

    @staticmethod
    def _file(visit):
        return VISITS / visit / f"{visit}.db"


class Default(WorkerEntrypoint):
    """Reached only through the site's Worker, as /api/agent/..."""

    async def fetch(self, request):  # noqa: PLR0911 - one answer for each kind of request
        url = URL.new(request.url)
        path = "/api" + url.pathname.removeprefix("/api/agent")
        plain = unquote(path)
        sent = request.headers
        body = await request.text() if request.method == "POST" else None
        if body is not None and len(body.encode()) > _LARGEST:
            return _json(413, {"detail": "too long"})
        if request.method == "POST" and "x-visit" not in sent:
            return _json(403, {"detail": "from the shop's own page only"})
        gate = self.env.GATE.get(self.env.GATE.idFromName("everybody"))
        # Only the site's own `live()` names this host. A visitor's request keeps the site's.
        if request.method == "GET" and plain == "/api/live" and url.hostname == "kazbek-agent":
            return _json(200, json.loads(await gate.today()))
        # Only the site's Worker uses this name, for whoever has the owner's pass.
        owner = url.hostname == "kazbek-owner"
        address = sent.get("cf-connecting-ip") or ""
        refused = await gate.take(request.method, path, address, owner)
        if refused:
            wait = json.loads(refused)[0]
            return _json(429, {"detail": "demo limit reached"}, {"Retry-After": str(wait)})
        if plain == "/api/visits" and request.method == "POST":
            visit = secrets.token_urlsafe(16)
            await self.env.VISIT.get(self.env.VISIT.idFromName(visit)).start(visit)
            return _json(200, {"visit": visit})
        visit = sent.get("x-visit") or ""
        if plain == "/api/people":
            visit = "people"  # one object answers the list of customers for everybody
            path = plain  # that object reads the address as it is written
        elif not _VISIT.fullmatch(visit):
            return _json(410, {"detail": "this visit has ended"})
        url.pathname = path
        stub = self.env.VISIT.get(self.env.VISIT.idFromName(visit))
        passed = {"method": request.method, "headers": request.js_object.headers, "body": body}
        return await stub.fetch(
            Request.new(url.toString(), to_js(passed, dict_converter=Object.fromEntries))
        )
