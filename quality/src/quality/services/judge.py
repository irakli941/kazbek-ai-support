"""Judges what people saw, in the background. The text lives only until the verdict."""

import asyncio
import logging
import random
import time
from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, JsonValue, StringConstraints

from quality.core.catalog import MODELS
from quality.core.judging import PROMPTS, VerdictError, to_check
from quality.core.routes import JUDGES, ROUTES, Lang, RouteName
from quality.services.gateway import Ask, Gateway, Metadata, Name, NoAnswerError, hidden
from quality.services.traces import Outcome, Traces

LOG = logging.getLogger("quality")
JUDGE_PROMPT = "yes or no"
JUDGE = " and ".join(MODELS[ROUTES[name].models[0]].label for name in JUDGES)
_PAUSES = (5.0, 30.0, 120.0)

type Text = Annotated[str, StringConstraints(max_length=20_000)]


class Seen(BaseModel):
    """What a person saw at the end of one question, sent by the part that showed it."""

    model_config = ConfigDict(extra="forbid")

    id: Name
    conversation: Name
    route: Literal["chatbot", "agent"]
    lang: Lang | None = None
    kind: Literal["answer", "unknown", "failed"]
    answer: Text = ""
    sources: Annotated[list[Text], Field(max_length=60)] = []


def request_for(
    seen_answer: str,
    sources: Sequence[str],
    conversation: str,
    prompt: str,
    route: RouteName = "judge",
) -> Ask:
    messages: list[dict[str, JsonValue]] = [
        {"role": "system", "content": PROMPTS[prompt].system},
        {"role": "user", "content": to_check(seen_answer, sources)},
    ]
    about = Metadata(conversation=conversation, step="judge")
    return Ask(model=route, metadata=about, messages=messages, max_tokens=2000)


@dataclass(slots=True)
class Judge:
    gateway: Gateway
    traces: Traces
    share: float = 1.0
    pauses: Sequence[float] = _PAUSES
    _running: set[asyncio.Task[None]] = field(default_factory=set)

    def hear(self, seen: Seen) -> None:
        checkable = seen.kind == "answer" and bool(seen.answer and seen.sources)
        chosen = checkable and random.random() < self.share  # noqa: S311 - a sample, not a secret
        outcome = Outcome(
            id=seen.id,
            at=time.time(),
            conversation=hidden(seen.conversation),
            route=seen.route,
            lang=seen.lang,
            kind=seen.kind,
            state="waiting" if chosen else "nothing to judge",
        )
        if self.traces.add_outcome(outcome) and chosen:
            task = asyncio.create_task(self._judge(seen))
            self._running.add(task)
            task.add_done_callback(self._running.discard)

    async def _judge(self, seen: Seen) -> None:
        reason = ""
        for pause in (0, *self.pauses):
            await asyncio.sleep(pause)
            try:
                backed = await self._verdict(seen)
            except NoAnswerError as error:
                reason = str(error)
                if error.limit:
                    break
            except VerdictError as error:
                reason = str(error)
                break  # it would say the same again
            except Exception as error:
                LOG.exception("a judgement failed")
                reason = type(error).__name__
                break
            else:
                self.traces.judged(seen.id, backed=backed, judge=JUDGE, reason="")
                return
        self.traces.judged(seen.id, backed=None, judge=None, reason=reason)

    async def _verdict(self, seen: Seen) -> bool:
        """One "no" is enough, so the second judge isn't asked after it. Asking both again after a
        failure costs nothing for the one that answered: its reply was kept."""
        for route in JUDGES:
            ask = request_for(seen.answer, seen.sources, seen.conversation, JUDGE_PROMPT, route)
            answer = await self.gateway.answer(ask)
            if not PROMPTS[JUDGE_PROMPT].read(answer.text):
                return False
        return True

    async def stop(self) -> None:
        for task in self._running:
            task.cancel()
        await asyncio.gather(*self._running, return_exceptions=True)
