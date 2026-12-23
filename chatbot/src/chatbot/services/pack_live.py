"""Gathers what the free host runs into live/src/: `uv run python -m chatbot.services.pack_live`.

The program there is this one's own files, copied, so there is no second chatbot to keep right.
"""

import json
import logging
import shutil
from collections.abc import Sequence
from dataclasses import asdict
from itertools import batched
from pathlib import Path

import httpx
from pydantic import BaseModel, ValidationError

from chatbot.core.passages import Passage
from chatbot.services.chat_models import ModelError, refused
from chatbot.services.live import EMBEDDER, Vector, fingerprint, pack_vectors, unit
from chatbot.services.settings import ROOT, Settings
from chatbot.services.shop import load_shop

LOG = logging.getLogger("chatbot")
LIVE = ROOT / "live"
PACKAGE = ROOT / "src" / "chatbot"
SERVICES = ("__init__", "assistant", "chat_models", "live", "telling")
_AT_ONCE = 50
KEYS_MISSING = (
    "The search needs Cloudflare. Set CLOUDFLARE_API_TOKEN and CLOUDFLARE_ACCOUNT_ID: "
    ".env.example says where they are, and they are free."
)


class _Result(BaseModel):
    data: list[list[float]]


class _Embedded(BaseModel):
    result: _Result


class Vectors(BaseModel):
    """Saved in the repo, because making them takes some of the day's free allowance."""

    fingerprint: str
    model: str
    count: int
    packed: str


def _read(answer: bytes, count: int) -> list[Vector]:
    try:
        made = _Embedded.model_validate_json(answer).result.data
    except ValidationError:
        made = []
    if len(made) != count or not all(map(any, made)):
        message = f"{EMBEDDER}: a reply without the vectors"
        raise ModelError(message, retry_after=5)
    return list(map(unit, made))


def embed(texts: Sequence[str], settings: Settings) -> list[Vector]:
    if not settings.has_cloudflare:
        raise ModelError(KEYS_MISSING)
    url = f"https://api.cloudflare.com/client/v4/accounts/{settings.cloudflare_account_id}/ai/run"
    vectors: list[Vector] = []
    with httpx.Client(headers=settings.cloudflare_headers, timeout=20) as client:
        for some in batched(texts, _AT_ONCE, strict=False):
            try:
                answer = client.post(f"{url}/{EMBEDDER}", json={"text": list(some)})
            except httpx.HTTPError as error:
                message = f"{EMBEDDER}: {type(error).__name__}"
                raise ModelError(message, retry_after=5) from error
            if not answer.is_success:
                raise refused(EMBEDDER, answer)
            vectors += _read(answer.content, len(some))
    return vectors


def page_vectors(
    shop: Sequence[Passage], settings: Settings, file: Path, *, instead: Path | None = None
) -> Vectors:
    """The saved ones, or new ones when a page or the search model changed. With `instead`, new ones
    go there and `file` stays as it is."""
    now = fingerprint(shop)
    for known in filter(None, (file, instead)):
        if known.exists():
            saved = Vectors.model_validate_json(known.read_bytes())
            if (saved.fingerprint, saved.model) == (now, EMBEDDER):
                return saved
    made = embed([passage.searchable for passage in shop], settings)
    saved = Vectors(fingerprint=now, model=EMBEDDER, count=len(made), packed=pack_vectors(made))
    to = instead or file
    to.parent.mkdir(parents=True, exist_ok=True)
    unfinished = to.with_suffix(".new")
    unfinished.write_text(saved.model_dump_json(indent=1) + "\n")
    unfinished.replace(to)
    LOG.info("made %d vectors", len(made))
    return saved


def pack(settings: Settings, live: Path = LIVE) -> None:
    shop = load_shop(settings.store_dir)
    saved = page_vectors(shop, settings, live / "vectors.json")
    write_program(shop_data(shop, saved), live / "src")


def shop_data(shop: Sequence[Passage], vectors: Vectors) -> str:
    pages = json.dumps([asdict(page) for page in shop], ensure_ascii=False)
    return f"PAGES = {pages!r}\nVECTORS = {vectors.packed!r}\n"


def write_program(data: str, to: Path) -> None:
    package = to / "chatbot"
    for folder, names in (
        ("core", [f.stem for f in (PACKAGE / "core").glob("*.py")]),
        ("services", SERVICES),
    ):
        (package / folder).mkdir(parents=True, exist_ok=True)
        for name in names:
            shutil.copy(PACKAGE / folder / f"{name}.py", package / folder / f"{name}.py")
    shutil.copy(PACKAGE / "__init__.py", package / "__init__.py")
    (to / "shop_data.py").write_text(data, encoding="utf-8")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    pack(Settings())
