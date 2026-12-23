"""Every setting the program reads, from the environment or quality/.env (see .env.example)."""

from collections.abc import Mapping
from pathlib import Path
from typing import Self

from pydantic import SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from quality.core.catalog import MODELS
from quality.core.routes import ROUTES, Limit, RouteName

ROOT = Path(__file__).parents[3]
EXAMPLE_KEY = "kazbek-on-this-computer"
_HERE = {"localhost", "127.0.0.1"}


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=ROOT / ".env",
        env_ignore_empty=True,
        extra="ignore",
        hide_input_in_errors=True,  # it would print part of a key
    )

    gemini_api_key: SecretStr = SecretStr("")
    cloudflare_api_token: SecretStr = SecretStr("")
    cloudflare_account_id: str = ""
    # An AI Gateway of yours, for its daily spending stop (docs/specs/ai-spend-stop.md). Cloudflare
    # refuses a name the account doesn't have, so nobody else gets ours.
    cloudflare_gateway: str = ""

    gateway_key: SecretStr = SecretStr(EXAMPLE_KEY)
    public_demo: bool = False
    # Requests and tokens a day, for each route: {"chatbot": [900, 900000]}
    limits: Mapping[RouteName, tuple[int, int]] = {}
    judge_share: float = 1.0  # of the answers
    # For a measurement: the one model that answers the parts, with no other behind it (ADR 0017).
    only_model: str = ""

    port: int = 8330
    hosts: list[str] = ["localhost", "127.0.0.1"]  # names the page may be opened under
    data_dir: Path = ROOT / ".cache"
    store_dir: Path = ROOT.parent / "store"

    @model_validator(mode="after")
    def _keys_that_fit(self) -> Self:
        if bool(self.cloudflare_api_token.get_secret_value()) != bool(self.cloudflare_account_id):
            message = "Set both CLOUDFLARE_API_TOKEN and CLOUDFLARE_ACCOUNT_ID, or neither."
            raise ValueError(message)
        if self.only_model and self.only_model not in MODELS:
            message = f"ONLY_MODEL must be one of: {', '.join(MODELS)}"
            raise ValueError(message)
        others_may_ask = self.public_demo or not set(self.hosts) <= _HERE
        if others_may_ask and self.gateway_key.get_secret_value() == EXAMPLE_KEY:
            message = (
                "PUBLIC_DEMO, or a name in HOSTS that isn't this computer's, needs a GATEWAY_KEY "
                "of its own: the example one is public."
            )
            raise ValueError(message)
        return self

    def limit(self, route: RouteName) -> Limit:
        return Limit(*self.limits[route]) if route in self.limits else ROUTES[route].limit
