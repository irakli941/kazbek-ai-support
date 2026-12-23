import os
import subprocess
import sys
from pathlib import Path

import httpx
import pytest

from chatbot.core.passages import Passage
from chatbot.services.chat_models import ModelError
from chatbot.services.pack_live import Vectors, embed, shop_data, write_program
from chatbot.services.settings import Settings

SHOP = [Passage("a#b", "ka", "მიწოდება", 'It\'s "8"', "8 ლარი\n", ("a#b",))]
SAVED = Vectors(fingerprint="x", model="m", count=1, packed="AAA=")


def test_the_copied_program_starts_from_its_own_files_alone(tmp_path: Path) -> None:
    write_program(shop_data(SHOP, SAVED), tmp_path)
    code = """
import json, chatbot.services.live as live, shop_data
page = json.loads(shop_data.PAGES)[0]
print(live.__file__, page["heading"], page["text"] == "8 ლარი\\n", shop_data.VECTORS)
"""
    ran = subprocess.run(
        [sys.executable, "-c", code],
        capture_output=True,
        text=True,
        check=True,
        env=os.environ | {"PYTHONPATH": str(tmp_path)},
    )
    assert ran.stdout.startswith(str(tmp_path))
    assert ran.stdout.strip().endswith('It\'s "8" True AAA=')


KEYS = {"cloudflare_api_token": "c", "cloudflare_account_id": "id"}


def cloudflare_says(monkeypatch: pytest.MonkeyPatch, answer: httpx.Response) -> None:
    client = httpx.Client
    transport = httpx.MockTransport(lambda _: answer)
    monkeypatch.setattr(httpx, "Client", lambda **kwargs: client(transport=transport, **kwargs))


@pytest.mark.parametrize("body", [{"result": None}, {"result": {"data": []}}, {}])
def test_a_reply_without_vectors_is_a_failed_search(
    monkeypatch: pytest.MonkeyPatch, body: dict[str, object]
) -> None:
    cloudflare_says(monkeypatch, httpx.Response(200, json=body))
    with pytest.raises(ModelError) as raised:
        embed(["tent"], Settings.model_validate(KEYS))
    assert raised.value.retry_after == 5


def test_the_days_spending_stop_is_not_a_short_wait(monkeypatch: pytest.MonkeyPatch) -> None:
    cloudflare_says(monkeypatch, httpx.Response(429, text="Spending limit exceeded"))
    with pytest.raises(ModelError) as raised:
        embed(["tent"], Settings.model_validate(KEYS))
    assert raised.value.retry_after == 86_400


def test_without_a_key_nothing_is_asked_and_no_wait_helps() -> None:
    with pytest.raises(ModelError, match="CLOUDFLARE_API_TOKEN") as raised:
        embed(["tent"], Settings.model_validate({"gemini_api_key": "g"}))
    assert raised.value.retry_after is None
