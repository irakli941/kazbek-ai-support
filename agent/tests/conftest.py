from pathlib import Path

import pytest

from agent.services.database import Database
from agent.services.files import ShopFiles, load_shop

STORE = Path(__file__).parents[2] / "store"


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
