"""Asks the live chat's own program the site's ready questions again and saves the answers:

    uv run python -m chatbot.services.save_answers ["A question to add or to ask again" ...]

For after a change to the shop's pages: without a question it asks all that are saved. It asks here
rather than at the published chat, which answers a visitor 10 questions an hour.
"""

import json
import logging
import sqlite3
import sys
import time
from collections.abc import Mapping, Sequence
from http import HTTPStatus

import httpx

from chatbot.services.live import (
    EMBEDDER,
    HostError,
    LiveChat,
    Vector,
    fingerprint,
    live_chat,
    unpack_vectors,
)
from chatbot.services.pack_live import LIVE, Vectors
from chatbot.services.settings import ROOT, Settings
from chatbot.services.shop import load_shop

LOG = logging.getLogger("chatbot")
PATIENCE = 12  # seconds, as on the host: then the next model is asked
SAVED = ROOT.parent / "site" / "public" / "saved" / "answers.json"


def _chat(client: httpx.Client, settings: Settings) -> LiveChat:
    url = f"https://api.cloudflare.com/client/v4/accounts/{settings.cloudflare_account_id}/ai/run"
    database = sqlite3.connect(":memory:")

    def run(model: str, body: Mapping[str, object]) -> Mapping[str, object]:
        try:
            answer = client.post(f"{url}/{model}", json=dict(body))
        except httpx.HTTPError as error:
            raise HostError(repr(error)) from error
        if not answer.is_success:
            raise HostError(answer.text[:200])
        result: Mapping[str, object] = answer.json()["result"]
        return result

    def embed(text: str) -> Vector:
        data = run(EMBEDDER, {"text": [text]})["data"]
        if not isinstance(data, list):
            raise HostError(str(data)[:200])
        vector: Vector = data[0]
        return vector

    def sql(query: str, *values: object) -> Sequence[Sequence[object]]:
        return database.execute(query, values).fetchall()

    shop = load_shop(settings.store_dir)
    saved = Vectors.model_validate_json((LIVE / "vectors.json").read_bytes())
    if (saved.fingerprint, saved.model) != (fingerprint(shop), EMBEDDER):
        message = "the vectors are of other pages: run chatbot.services.pack_live first"
        raise SystemExit(message)
    return live_chat(shop, unpack_vectors(saved.packed, saved.count), embed, run, sql)


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    logging.getLogger("httpx").setLevel(logging.WARNING)
    settings = Settings()
    answers: dict[str, object] = json.loads(SAVED.read_bytes())
    with httpx.Client(headers=settings.cloudflare_headers, timeout=PATIENCE) as client:
        chat = _chat(client, settings)
        for number, question in enumerate(sys.argv[1:] or list(answers)):
            # An address of its own for each, or the visitor's limit would stop at the tenth.
            address = f"10.0.{number}.1"
            reply = chat.ask(json.dumps({"question": question}), address, time.time())
            if reply.status != HTTPStatus.OK:
                message = f"{question}: {reply.status} {reply.body}"
                raise SystemExit(message)
            answers[question] = told = json.loads(reply.body)
            LOG.info("%s\n  %s: %s", question, (told["model"] or {}).get("name"), told["text"])
    SAVED.write_text(json.dumps(answers, ensure_ascii=False, indent=1) + "\n")


if __name__ == "__main__":
    main()
