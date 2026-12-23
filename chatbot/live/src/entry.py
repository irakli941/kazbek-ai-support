"""The free host's side of the live chat: its models, its storage and its requests.

Everything that decides something is in chatbot/services/live.py, which has the tests.
"""

import asyncio
import json
import time

from js import JSON, URL
from pyodide.ffi import JsException, JsProxy, run_sync
from shop_data import PAGES, VECTORS
from workers import DurableObject, Response, WorkerEntrypoint

from chatbot.core.passages import Passage
from chatbot.services.chat_models import LIVE_GATEWAY_ID
from chatbot.services.live import EMBEDDER, HostError, live_chat, unpack_vectors, unwanted

# Made for each call: the host refuses to start with a JS object made while loading.
_THROUGH_GATEWAY = json.dumps({"gateway": {"id": LIVE_GATEWAY_ID, "skipCache": True}})
PATIENCE = 12  # seconds: the first model sometimes opens a reply and then sends nothing
SHOP = [Passage(**page | {"sections": tuple(page["sections"])}) for page in json.loads(PAGES)]


class Chat(DurableObject):
    """One for everybody, so that the limits are counted in one place."""

    def __init__(self, ctx, env):
        super().__init__(ctx, env)
        vectors = unpack_vectors(VECTORS, len(SHOP))
        self.chat = live_chat(SHOP, vectors, self._embed, self._run, self._sql)

    async def ask(self, body, address, owner):
        reply = self.chat.ask(body, address, time.time(), owner=owner)
        return json.dumps([reply.status, reply.body, dict(reply.headers)])

    async def numbers(self):
        return self.chat.numbers(time.time())

    def _run(self, model, body):
        # The models take a moment, and other questions go on meanwhile.
        call = self.env.AI.run(
            model, JSON.parse(json.dumps(dict(body))), JSON.parse(_THROUGH_GATEWAY)
        )
        try:
            result = run_sync(asyncio.wait_for(call, PATIENCE))
        except TimeoutError as error:
            message = f"{model}: no reply in {PATIENCE} seconds"
            raise HostError(message) from error
        except JsException as error:
            raise HostError(str(error)) from error
        # Some versions of the host hand back a Python dict here, others a JS object.
        return json.loads(JSON.stringify(result)) if isinstance(result, JsProxy) else result

    def _embed(self, text):
        return self._run(EMBEDDER, {"text": [text]})["data"][0]

    def _sql(self, query, *values):
        return [list(row) for row in self.ctx.storage.sql.exec(query, *values).raw().toArray()]


class Default(WorkerEntrypoint):
    async def fetch(self, request):
        sent = request.headers
        chat = self.env.CHAT.get(self.env.CHAT.idFromName("everybody"))
        # Only the site's own `live()` names this host. A visitor's request keeps the site's.
        if request.method == "GET" and request.url == "https://kazbek-chat/api/live":
            kept = {"Content-Type": "application/json", "Cache-Control": "no-store"}
            return Response(await chat.numbers(), headers=kept)
        refused = unwanted(
            request.method, sent.get("content-type") or "", sent.get("content-length") or ""
        )
        if refused:
            return Response("", status=refused)
        address = sent.get("cf-connecting-ip") or ""
        # Only the site's Worker uses this name, for whoever has the owner's pass.
        owner = URL.new(request.url).hostname == "kazbek-owner"
        status, body, headers = json.loads(await chat.ask(await request.text(), address, owner))
        kept = {"Content-Type": "application/json", "Cache-Control": "no-store"}
        return Response(body, status=status, headers=headers | kept)
