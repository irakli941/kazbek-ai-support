"""How a tool server learns who it works for: from the program that starts it, never the model."""

import time
from collections.abc import Callable
from functools import wraps
from pathlib import Path

from mcp.types import ToolAnnotations
from pydantic import TypeAdapter
from pydantic_settings import BaseSettings, SettingsConfigDict

from agent.core.shop import Lang

READS = ToolAnnotations(read_only_hint=True, open_world_hint=False)
CHANGES = ToolAnnotations(read_only_hint=False, idempotent_hint=True, open_world_hint=False)


class ServerSettings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="AGENT_", extra="ignore")

    store_dir: Path
    database: Path = Path()
    customer: str = ""
    conversation: str = ""
    lang: Lang = "en"
    faults: str = ""


HANGS = -2


class BrokenToolError(Exception):
    """A tool broken on purpose, to test and show what the agent does then."""


_FAULTS = TypeAdapter(dict[str, int])


def breaks[**P, R](faults: str) -> Callable[[Callable[P, R]], Callable[P, R]]:
    """`{"track_parcel": 2}` makes that tool fail twice and then work. -1 breaks it for good,
    -2 makes it hang."""
    left = _FAULTS.validate_json(faults) if faults else {}

    def wrap(tool: Callable[P, R]) -> Callable[P, R]:
        name = getattr(tool, "__name__", "")
        if name not in left:
            return tool

        @wraps(tool)
        def broken(*args: P.args, **kwargs: P.kwargs) -> R:
            if left[name] == HANGS:
                time.sleep(60)
            if left[name]:
                left[name] -= left[name] > 0
                raise BrokenToolError(name)
            return tool(*args, **kwargs)

        return broken

    return wrap
