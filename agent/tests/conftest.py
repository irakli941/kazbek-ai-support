from pathlib import Path

import pytest

from agent.services.database import Database
from agent.services.files import ShopFiles, load_shop
from agent.services.settings import Settings

STORE = Path(__file__).parents[2] / "store"


@pytest.fixture(autouse=True)
def no_env_file(monkeypatch: pytest.MonkeyPatch) -> None:
    """The tests pass on a fresh clone, whatever someone's own agent/.env says."""
    monkeypatch.setitem(Settings.model_config, "env_file", None)
    for name in Settings.model_fields:
        monkeypatch.delenv(name.upper(), raising=False)


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture(scope="session")
def shop() -> ShopFiles:
    return load_shop(STORE)


@pytest.fixture
def database(tmp_path: Path, shop: ShopFiles) -> Database:
    database = Database(tmp_path / "shop.db")
    database.fill(shop)
    return database
