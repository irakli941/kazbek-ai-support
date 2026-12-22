from collections.abc import Generator

import pytest

from quality.services.settings import Settings
from tests.fakes import Providers


@pytest.fixture(autouse=True)
def _no_env(monkeypatch: pytest.MonkeyPatch) -> None:
    """The tests say the same with and without a .env on this computer."""
    monkeypatch.setitem(Settings.model_config, "env_file", None)


@pytest.fixture
def providers() -> Generator[Providers]:
    made = Providers()
    yield made
    for traces in made.opened:
        traces.close()
