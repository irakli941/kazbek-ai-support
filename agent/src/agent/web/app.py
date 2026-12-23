"""The chat page and the support desk behind one address. The page asks, waits and shows; every
rule lives in the services."""

import asyncio
import logging
from collections.abc import AsyncGenerator, Awaitable, Mapping
from contextlib import asynccontextmanager
from http import HTTPStatus
from pathlib import Path
from typing import Annotated

from fastapi import Depends, FastAPI, Header, HTTPException, Request, Response
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, StringConstraints
from starlette.middleware.base import RequestResponseEndpoint

from agent.core.shop import Lang
from agent.services.conversations import (
    Conversation,
    everything_said,
    load,
    log_lines,
    new_conversation,
)
from agent.services.database import Database
from agent.services.loop import Spent
from agent.services.orders import OrderDesk
from agent.services.payments import AlreadyDecidedError, decide_refund, refunds, tickets
from agent.services.runner import Agent, BusyError
from agent.services.visits import Visits
from agent.web.people import ABOUT, TRY

_HEADERS = {
    "Content-Security-Policy": "default-src 'self'; img-src 'self' data:; frame-ancestors 'none'",
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
    "Cache-Control": "no-cache",
}
_log = logging.getLogger(__name__)


class NewChat(BaseModel):
    customer: str
    lang: Lang


class NewMessage(BaseModel):
    text: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]


class Answer(BaseModel):
    agree: bool


class Decision(BaseModel):
    approve: bool
    note: Annotated[str, StringConstraints(strip_whitespace=True)] = Field("", max_length=300)


class Turns:
    """Messages being answered. The page doesn't wait for them, it looks again."""

    def __init__(self) -> None:
        self._running: set[asyncio.Future[Spent]] = set()

    def run(self, work: Awaitable[Spent]) -> None:
        task = asyncio.ensure_future(work)
        self._running.add(task)
        task.add_done_callback(self._ended)

    def _ended(self, task: asyncio.Future[Spent]) -> None:
        self._running.discard(task)
        if not task.cancelled() and (error := task.exception()):
            _log.error("a message failed", exc_info=error)

    async def stop(self) -> None:
        for task in self._running:
            task.cancel()
        await asyncio.gather(*self._running, return_exceptions=True)


# A header no form or link can set: another website can't make the visitor's browser send it.
VisitHeader = Annotated[str, Header(alias="X-Visit")]


def create_app(agent: Agent, visits: Visits, hosts: list[str]) -> FastAPI:  # noqa: C901 - one function per address
    turns = Turns()

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncGenerator[None]:
        visits.free_stuck()
        yield
        await turns.stop()

    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None, lifespan=lifespan)
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=hosts)

    @app.middleware("http")
    async def headers(request: Request, go_on: RequestResponseEndpoint) -> Response:
        response = await go_on(request)
        response.headers.update(_HEADERS)
        if request.url.path.startswith("/api/"):  # a chat may hold a name, an address or an account
            response.headers["Cache-Control"] = "no-store"
        return response

    @app.exception_handler(BusyError)
    @app.exception_handler(AlreadyDecidedError)
    async def too_late(_: Request, error: Exception) -> JSONResponse:
        return JSONResponse({"detail": str(error)}, HTTPStatus.CONFLICT)

    def visit(x_visit: VisitHeader) -> Database:
        try:
            return visits.existing(x_visit)
        except LookupError as error:
            raise HTTPException(HTTPStatus.GONE, str(error)) from error

    def chat(chat_id: str, database: Annotated[Database, Depends(visit)]) -> Conversation:
        try:
            return load(database, chat_id)
        except LookupError as error:
            raise HTTPException(HTTPStatus.NOT_FOUND, str(error)) from error

    type Visit = Annotated[Database, Depends(visit)]
    type Chat = Annotated[Conversation, Depends(chat)]

    @app.get("/api/people")
    async def people() -> list[Mapping[str, object]]:
        return [
            {"id": person.id, "name": person.name, "about": ABOUT[person.id], "try": TRY[person.id]}
            for person in agent.shop.customers.values()
        ]

    @app.post("/api/visits")
    async def start_visit(x_visit: VisitHeader) -> Mapping[str, str]:
        del x_visit  # only asked for so that no other website can call this
        return {"visit": visits.start()}

    @app.post("/api/chats")
    async def start_chat(database: Visit, new: NewChat) -> Mapping[str, str]:
        if new.customer not in agent.shop.customers:
            raise HTTPException(HTTPStatus.NOT_FOUND, "there is no such customer")
        return {"chat": new_conversation(database, new.customer, new.lang).id}

    @app.get("/api/chats/{chat_id}")
    async def look(database: Visit, talk: Chat, lang: Lang) -> Mapping[str, object]:
        customer = agent.shop.customers[talk.customer]
        return {
            "state": talk.state,
            "model": talk.model,
            "waiting": talk.waiting.question if talk.waiting else None,
            "said": everything_said(database, talk.id),
            "log": log_lines(database, talk.id),
            "orders": OrderDesk(database, agent.shop, customer, talk.id, lang).list_orders(),
            "refunds": refunds(database, agent.shop, lang),
            "tickets": tickets(database),
        }

    @app.post("/api/chats/{chat_id}/messages", status_code=HTTPStatus.ACCEPTED)
    async def send(database: Visit, talk: Chat, message: NewMessage) -> None:
        turns.run(agent.hear(database, talk, message.text))

    @app.post("/api/chats/{chat_id}/confirm", status_code=HTTPStatus.ACCEPTED)
    async def confirm(database: Visit, talk: Chat, answer: Answer) -> None:
        turns.run(agent.confirm(database, talk, agree=answer.agree))

    @app.post("/api/chats/{chat_id}/again", status_code=HTTPStatus.ACCEPTED)
    async def again(database: Visit, talk: Chat) -> None:
        turns.run(agent.again(database, talk))

    @app.post("/api/refunds/{refund_id}")
    async def decide(database: Visit, refund_id: int, decision: Decision) -> None:
        decide_refund(database, refund_id, approve=decision.approve, note=decision.note)

    app.mount("/brand", StaticFiles(directory=agent.store_dir / "brand"))
    app.mount("/", StaticFiles(directory=Path(__file__).parent / "static", html=True))
    return app
