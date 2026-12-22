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
from pydantic import BaseModel

from chatbot.core.passages import Passage
from chatbot.services.chat_models import AI_GATEWAY
from chatbot.services.live import EMBEDDER, Vector, fingerprint, pack_vectors, unit
from chatbot.services.settings import ROOT, Settings
from chatbot.services.shop import load_shop

LOG = logging.getLogger("chatbot")
LIVE = ROOT / "live"
PACKAGE = ROOT / "src" / "chatbot"
SERVICES = ("__init__", "assistant", "chat_models", "live", "telling")
_AT_ONCE = 50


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


def _embed(texts: Sequence[str], settings: Settings) -> list[Vector]:
    url = f"https://api.cloudflare.com/client/v4/accounts/{settings.cloudflare_account_id}/ai/run"
    headers = {"Authorization": f"Bearer {settings.cloudflare_api_token.get_secret_value()}"}
    headers |= AI_GATEWAY
    vectors: list[Vector] = []
    with httpx.Client(headers=headers, timeout=60) as client:
        for some in batched(texts, _AT_ONCE, strict=False):
            answer = client.post(f"{url}/{EMBEDDER}", json={"text": list(some)})
            if not answer.is_success:
                message = f"{EMBEDDER}: HTTP {answer.status_code} {answer.text[:200]}"
                raise SystemExit(message)
            vectors += map(unit, _Embedded.model_validate_json(answer.content).result.data)
    return vectors


def pack(settings: Settings, live: Path = LIVE) -> None:
    shop = load_shop(settings.store_dir)
    file = live / "vectors.json"
    now = fingerprint(shop)
    saved = Vectors.model_validate_json(file.read_bytes()) if file.exists() else None
    if saved is None or (saved.fingerprint, saved.model) != (now, EMBEDDER):
        made = _embed([passage.searchable for passage in shop], settings)
        saved = Vectors(fingerprint=now, model=EMBEDDER, count=len(made), packed=pack_vectors(made))
        file.write_text(saved.model_dump_json(indent=1) + "\n")
        LOG.info("made %d vectors", len(made))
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
