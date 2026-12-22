"""An answer as the page gets it, the same from this computer and from the live chat."""

from dataclasses import dataclass
from http import HTTPStatus
from typing import Annotated, Literal

from pydantic import BaseModel, StringConstraints

from chatbot.core.passages import Lang
from chatbot.services.assistant import REFUSE_BELOW, Answer, NotFoundHereError
from chatbot.services.chat_models import ModelError, Reply

_NOT_NOW = 300  # seconds: a busy model asks for a minute at most. Longer is a used-up day


class Ask(BaseModel):
    question: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]
    # One of the passages found for this question, to see the answer without it.
    without: Annotated[str, StringConstraints(max_length=100)] | None = None


class FoundPassage(BaseModel):
    id: str
    title: str
    text: str
    lang: Lang
    score: float
    by_keywords: int | None
    by_meaning: int | None
    cited: int | None  # its number in the answer


class ModelUse(BaseModel):
    name: str
    seconds: float
    tokens_read: int
    tokens_written: int
    dollars: float | None  # at list price
    kept: bool  # the gateway had the reply from an earlier question


class Told(BaseModel):
    kind: Literal["answer", "unknown"]
    text: str
    lang: Lang
    searched: str
    how: Literal["typed", "georgian", "reworded"]
    passages: list[FoundPassage]
    refuse_below: float
    model: ModelUse | None  # None when the pages had nothing and no model was asked
    seconds: float


def _passages(answer: Answer) -> list[FoundPassage]:
    numbers = {p.id: n for n, p in enumerate(answer.checked.sources, start=1)}
    return [
        FoundPassage(
            id=hit.passage.id,
            title=f"{hit.passage.page}: {hit.passage.heading}",
            text=hit.passage.text,
            lang=hit.passage.lang,
            score=hit.score,
            by_keywords=hit.places.by_keywords,
            by_meaning=hit.places.by_meaning,
            cited=numbers.get(hit.passage.id),
        )
        for hit in answer.hits
    ]


def _model_use(calls: list[Reply]) -> ModelUse | None:
    if not calls:
        return None
    dollars = [call.dollars for call in calls if call.dollars is not None]
    return ModelUse(
        name=calls[-1].model,
        seconds=sum(call.seconds for call in calls),
        tokens_read=sum(call.prompt_tokens for call in calls),
        tokens_written=sum(call.completion_tokens for call in calls),
        dollars=sum(dollars) if len(dollars) == len(calls) else None,
        kept=calls[-1].kept,
    )


def told(answer: Answer, seconds: float, refuse_below: float = REFUSE_BELOW) -> Told:
    return Told(
        kind=answer.checked.kind,
        text=answer.checked.text,
        lang=answer.lang,
        searched=answer.found.searched,
        how=answer.found.how,
        passages=_passages(answer),
        refuse_below=refuse_below,
        model=_model_use(answer.calls),
        seconds=seconds,
    )


@dataclass(frozen=True, slots=True)
class Refusal:
    status: HTTPStatus
    detail: str
    retry_after: int | None = None  # seconds


def limit_reached(wait: float) -> Refusal:
    """The page says when to come back, and offers no "Try again"."""
    return Refusal(HTTPStatus.TOO_MANY_REQUESTS, "demo limit reached", int(wait) + 1)


def refusal(error: NotFoundHereError | ModelError) -> Refusal:
    if isinstance(error, NotFoundHereError):
        return Refusal(HTTPStatus.UNPROCESSABLE_ENTITY, "that passage isn't among the found ones")
    if error.retry_after is not None and error.retry_after >= _NOT_NOW:
        return limit_reached(error.retry_after)
    return Refusal(HTTPStatus.SERVICE_UNAVAILABLE, "no model answered")
