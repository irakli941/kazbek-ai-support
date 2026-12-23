"""The chat page on this computer searches as the live one does."""

from collections.abc import Sequence
from dataclasses import replace
from pathlib import Path

import pytest

from chatbot.services import on_this_computer, pack_live
from chatbot.services.live import Vector
from chatbot.services.on_this_computer import shop_assistant, shop_search
from chatbot.services.pack_live import LIVE
from chatbot.services.settings import Settings
from chatbot.services.shop import load_shop

CLOUDFLARE = {"cloudflare_api_token": "c", "cloudflare_account_id": "id"}


@pytest.mark.parametrize("keys", [{}, {"gemini_api_key": "g"}, {"gateway_url": "http://x"}])
def test_without_cloudflares_key_it_says_what_is_missing(keys: dict[str, str]) -> None:
    with pytest.raises(SystemExit, match="CLOUDFLARE_API_TOKEN"):
        shop_assistant(Settings.model_validate(keys))


def test_only_the_question_is_sent_away_to_be_searched(monkeypatch: pytest.MonkeyPatch) -> None:
    """The pages' vectors are saved in the repo."""
    asked: list[str] = []

    def embed(texts: Sequence[str], _: Settings) -> list[Vector]:
        asked.extend(texts)
        return [[1.0] + [0.0] * 1023]

    for module in (on_this_computer, pack_live):
        monkeypatch.setattr(module, "embed", embed)
    settings = Settings.model_validate(CLOUDFLARE)
    shop_search(load_shop(settings.store_dir), settings)("How much is delivery?", "en")
    assert asked == ["How much is delivery?"]


def test_another_shops_vectors_never_replace_the_live_sites(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    made: list[int] = []

    def embed(texts: Sequence[str], _: Settings) -> list[Vector]:
        made.append(len(texts))
        return [[1.0] + [0.0] * 1023 for _ in texts]

    monkeypatch.setattr(pack_live, "embed", embed)
    settings = Settings.model_validate(CLOUDFLARE | {"cache_dir": tmp_path})
    page = load_shop(settings.store_dir)[0]
    before = (LIVE / "vectors.json").read_bytes()
    for _ in range(2):
        shop_search([replace(page, text="Another shop's page.")], settings)
    assert (LIVE / "vectors.json").read_bytes() == before
    assert made == [1]  # and they are made once
