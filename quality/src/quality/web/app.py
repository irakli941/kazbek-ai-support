"""The addresses the parts call, and the dashboard's. Every rule lives in the services."""

import secrets
import time
from collections.abc import AsyncGenerator, Awaitable, Callable, Mapping
from contextlib import asynccontextmanager
from http import HTTPStatus
from pathlib import Path
from typing import Annotated, Literal

from fastapi import Depends, FastAPI, Header, HTTPException, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, JsonValue

from quality.core.catalog import MODELS
from quality.core.routes import ROUTES, RouteName
from quality.services.gateway import Ask, Gateway, NoAnswerError
from quality.services.judge import Judge, Seen
from quality.services.measured import Measured
from quality.services.overview import Overview, look_back
from quality.services.settings import Settings
from quality.services.traces import Traces

_HEADERS = {
    "Content-Security-Policy": "default-src 'self'; img-src 'self' data:; frame-ancestors 'none'",
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
    "Cache-Control": "no-cache",
}
_DAY = 86_400
_HERE = ("localhost", "127.0.0.1")


class About(BaseModel):
    google_reads: bool


def _error(status: int, message: str, headers: Mapping[str, str] | None = None) -> JSONResponse:
    """In the shape OpenAI's clients expect."""
    return JSONResponse({"error": {"message": message}}, status, headers)


def create_app(  # noqa: C901 - one function per address
    settings: Settings, gateway: Gateway, judge: Judge, traces: Traces, measured: Measured
) -> FastAPI:
    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncGenerator[None]:
        traces.tidy(time.time())
        yield
        await judge.stop()
        traces.close()

    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None, lifespan=lifespan)
    # The parts call it on this computer, whatever name the page has for visitors.
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=[*settings.hosts, *_HERE])

    @app.middleware("http")
    async def headers(
        request: Request, go_on: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        response = await go_on(request)
        response.headers.update(_HEADERS)
        return response

    @app.exception_handler(RequestValidationError)
    async def odd(_: Request, error: RequestValidationError) -> JSONResponse:
        # Where it is wrong, not what was sent: that may be a chat.
        places = ", ".join(".".join(map(str, one["loc"][1:])) for one in error.errors()[:5])
        return _error(HTTPStatus.UNPROCESSABLE_ENTITY, f"not accepted: {places}")

    @app.exception_handler(NoAnswerError)
    async def no_answer(_: Request, error: NoAnswerError) -> JSONResponse:
        status = HTTPStatus.TOO_MANY_REQUESTS if error.limit else HTTPStatus.SERVICE_UNAVAILABLE
        return _error(status, str(error), {"Retry-After": str(int(error.retry_after) + 1)})

    def key(authorization: Annotated[str, Header()] = "") -> None:
        right = f"Bearer {settings.gateway_key.get_secret_value()}"
        if not secrets.compare_digest(authorization.encode(), right.encode()):
            raise HTTPException(HTTPStatus.UNAUTHORIZED, "the gateway's key is missing or wrong")

    @app.get("/v1/about", dependencies=[Depends(key)])
    async def about() -> About:
        """So a part's page can say who may read what people type."""
        names: tuple[RouteName, ...] = tuple(ROUTES)
        asked = {model for name in names for model in gateway.order(name, None)}
        return About(google_reads=any(MODELS[model].provider == "google" for model in asked))

    @app.post("/v1/chat/completions", dependencies=[Depends(key)])
    async def complete(ask: Ask) -> Mapping[str, JsonValue]:
        return (await gateway.answer(ask)).body

    @app.post("/v1/outcomes", dependencies=[Depends(key)], status_code=HTTPStatus.ACCEPTED)
    async def outcome(seen: Seen) -> None:
        judge.hear(seen)

    @app.get("/api/traffic")
    async def traffic(days: Literal["1", "7", "30"] = "7") -> Overview:
        now = time.time()
        return look_back(traces, now, now - int(days) * _DAY)

    @app.get("/api/measured")
    async def measurements() -> Measured:
        return measured

    app.mount("/brand", StaticFiles(directory=settings.store_dir / "brand"))
    app.mount("/", StaticFiles(directory=Path(__file__).parent / "static", html=True))
    return app
