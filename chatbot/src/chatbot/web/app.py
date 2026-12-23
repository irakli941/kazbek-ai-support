"""The chat page and the address it asks. Every rule lives in the services."""

import hashlib
import logging
import secrets
import threading
import time
import uuid
from collections.abc import Awaitable, Callable
from pathlib import Path

from fastapi import BackgroundTasks, FastAPI, HTTPException, Request, Response
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from chatbot.core.limits import DemoLimits, network_of
from chatbot.services.assistant import Assistant, NotFoundHereError
from chatbot.services.chat_models import ModelError
from chatbot.services.live import REFUSE_BELOW
from chatbot.services.settings import Settings
from chatbot.services.telling import Ask, Refusal, Told, limit_reached, refusal, told

LOG = logging.getLogger("chatbot")
_HEADERS = {
    "Content-Security-Policy": "default-src 'self'; img-src 'self' data:; frame-ancestors 'none'",
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
    "Cache-Control": "no-cache",
}


class About(BaseModel):
    google_reads: bool


def _limits(settings: Settings) -> Callable[[Request], None]:
    """Off unless the demo's numbers are set. Addresses are kept only as hashes, in memory."""
    if not (settings.demo_per_visitor_hour and settings.demo_per_day):
        return lambda _: None
    limits = DemoLimits(settings.demo_per_visitor_hour, settings.demo_per_day)
    key = secrets.token_bytes(16)
    one_at_a_time = threading.Lock()

    def take(request: Request) -> None:
        lines = request.headers.getlist(settings.visitor_header) if settings.visitor_header else []
        # The last address is the host's. Any before it, in the same line or in one of its own,
        # are whatever the visitor sent.
        address = ",".join(lines).split(",")[-1].strip() or (
            request.client.host if request.client else ""
        )
        visitor = hashlib.blake2b(network_of(address).encode(), key=key).hexdigest()
        with one_at_a_time:
            wait = limits.take(visitor, time.monotonic())
        if wait is not None:
            raise _http(limit_reached(wait))

    return take


def _http(why: Refusal) -> HTTPException:
    headers = None if why.retry_after is None else {"Retry-After": str(why.retry_after)}
    return HTTPException(why.status, why.detail, headers=headers)


def create_app(assistant: Assistant, settings: Settings) -> FastAPI:
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=settings.hosts)
    take = _limits(settings)

    @app.middleware("http")
    async def headers(
        request: Request, go_on: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        response = await go_on(request)
        response.headers.update(_HEADERS)
        return response

    @app.get("/api/about")
    def about() -> About:
        gateway = settings.gateway
        return About(google_reads=gateway.google_reads() if gateway else settings.google_reads)

    @app.post("/api/ask")
    def ask(asked: Ask, request: Request, afterwards: BackgroundTasks) -> Told:
        take(request)
        asked_as = uuid.uuid4().hex
        started = time.perf_counter()
        try:
            answer = assistant.ask(asked.question, without=asked.without, asked_as=asked_as)
        except (NotFoundHereError, ModelError) as error:
            if isinstance(error, ModelError):
                LOG.exception("no model answered")
            raise _http(refusal(error)) from error
        if settings.gateway and asked.without is None:
            afterwards.add_task(settings.gateway.tell, asked_as, answer.lang, answer.checked)
        return told(answer, time.perf_counter() - started, REFUSE_BELOW)

    app.mount("/brand", StaticFiles(directory=settings.store_dir / "brand"))
    app.mount("/", StaticFiles(directory=Path(__file__).parent / "static", html=True))
    return app
