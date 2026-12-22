"""Plays the test set with a real model and saves everything:

    uv run python -m agent.evals.run --model gemini-3.5-flash-lite --split dev

Safe to stop and start again: what is saved is not played twice. It ends with 75 when a limit
stopped it, and the `USED` line says what it asked for (ADR 0017)."""

import argparse
import asyncio
import sys
import time
from collections.abc import Sequence
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime

from pydantic import JsonValue

from agent.evals.cases import Play, load_cases, plays
from agent.evals.playing import Recorder, play_case, stamp
from agent.evals.results import Line, add, problems, read, table
from agent.services.chat_models import Message, Model, ModelError, Reply
from agent.services.files import load_shop
from agent.services.runner import Agent
from agent.services.settings import Settings

_TRIES = 8
_TOO_LONG = 600  # seconds
STOPPED = 75  # a limit stopped the run: start it again later


class Stopped(SystemExit):
    """Not an Exception, so that the agent can't take it for a model's failure and save it."""

    def __init__(self, why: str) -> None:
        super().__init__(STOPPED)
        self.why = why


@dataclass
class Patient:
    """Waits when the free tier is full or overloaded, so that no result is really about that."""

    model: Model
    every: float  # seconds between two calls
    calls: int = 0
    read: int = 0
    wrote: int = 0
    turn_seconds: float = float("inf")
    _next: float = 0
    _turn: asyncio.Lock = field(default_factory=asyncio.Lock)

    @property
    def name(self) -> str:
        return self.model.name

    async def reply(self, messages: Sequence[Message], tools: Sequence[JsonValue]) -> Reply:
        for left in reversed(range(_TRIES)):
            async with self._turn:
                await asyncio.sleep(max(0, self._next - time.monotonic()))
                self._next = time.monotonic() + self.every
            try:
                reply = await self.model.reply(messages, tools)
            except ModelError as error:
                if error.retry_after is None:
                    raise
                if not left or error.retry_after > _TOO_LONG:
                    message = f"gave up waiting, start again later: {error}"
                    raise Stopped(message) from error
                self._next = max(self._next, time.monotonic() + error.retry_after)
                continue
            self.calls += 1
            self.read += reply.prompt_tokens
            self.wrote += reply.completion_tokens
            return reply
        raise AssertionError


async def main() -> None:
    ask = argparse.ArgumentParser(description=__doc__)
    ask.add_argument("--model", required=True, help="a hosted model's name")
    ask.add_argument("--split", choices=("dev", "test"), required=True)
    ask.add_argument("--runs", type=int, default=1)
    ask.add_argument("--short", action="store_true", help="the short instructions")
    ask.add_argument("--no-sub-agent", action="store_true", help="the agent reads pages itself")
    ask.add_argument("--a-minute", type=int, default=12, help="model calls in a minute")
    ask.add_argument("--at-once", type=int, default=4)
    ask.add_argument("--only", default="", help="cases whose name starts with this")
    options = ask.parse_args()

    settings = Settings()
    model = Patient(settings.hosted(options.model), every=60 / options.a_minute)
    # A file is named after the last part of the model's name: Cloudflare's have slashes.
    label = (
        options.model.rsplit("/", 1)[-1]
        + "-short" * options.short
        + "-no-sub-agent" * options.no_sub_agent
    )
    agent = Agent(
        [model],
        load_shop(settings.store_dir),
        settings.store_dir,
        wording="short" if options.short else "detailed",
        sub_agent=not options.no_sub_agent,
    )
    now = await stamp(agent)
    done = {(line.run, line.outcome.play) for line in read(label) if line.stamp == now}
    limit = asyncio.Semaphore(options.at_once)

    async def one(run: int, play: Play) -> None:
        async with limit:
            recorder = Recorder(model)
            outcome = await play_case(replace(agent, models=[recorder]), play)
            date = datetime.now(UTC).date().isoformat()
            line = Line(
                run=run,
                stamp=now,
                model=model.name,
                date=date,
                outcome=outcome,
                replies=recorder.replies,
            )
            add(label, line)
            print(".", end="", flush=True)

    try:
        async with asyncio.TaskGroup() as group:
            for run in range(1, options.runs + 1):
                for play in plays(load_cases(), options.split):
                    if (run, play.id) not in done and play.id.startswith(options.only):
                        group.create_task(one(run, play))
    finally:
        print(f"\nUSED {model.calls} {model.read} {model.wrote}")
    print("\n".join([table(label, options.split), *problems(label, options.split)]))


def start() -> None:
    """Giving up comes out of the task groups wrapped, and one line is enough to read."""
    reason: BaseException | None = None
    try:
        asyncio.run(main())
    except* SystemExit as stopped:
        reason = stopped
        while isinstance(reason, BaseExceptionGroup):
            reason = reason.exceptions[0]
    if isinstance(reason, Stopped):
        print(reason.why)
    if isinstance(reason, SystemExit):
        sys.exit(reason.code)


if __name__ == "__main__":
    start()
