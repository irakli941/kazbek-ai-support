"""Every setting the program reads, from the environment or chatbot/.env (see .env.example)."""

from pathlib import Path
from typing import Self

from pydantic import NonNegativeInt, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from chatbot.services.chat_models import (
    NO_THINKING,
    OWN_WORDS,
    PRICES,
    THINKS,
    ChatModel,
    Price,
)
from chatbot.services.gateway import Gateway

ROOT = Path(__file__).parents[3]
_GEMINI = "https://generativelanguage.googleapis.com/v1beta/openai"
_GEMINI_MODEL = "gemini-3.5-flash-lite"
_GEMMA = "@cf/google/gemma-4-26b-a4b-it"
_CLOUDFLARE = "https://api.cloudflare.com/client/v4/accounts/{}/ai/v1"
# It sometimes opens a reply and then sends nothing. The slowest of 87 answers took 10.1 seconds.
_CLOUDFLARE_TIMEOUT = 12
_THINKING_TIMEOUT = 90  # for a model that thinks before every answer
_FREE = Price(0, 0)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=ROOT / ".env",
        env_ignore_empty=True,
        extra="ignore",
        hide_input_in_errors=True,  # it would print part of a key
    )

    store_dir: Path = ROOT.parent / "store"
    cache_dir: Path = ROOT / ".cache"

    gemini_api_key: SecretStr = SecretStr("")
    cloudflare_api_token: SecretStr = SecretStr("")
    cloudflare_account_id: str = ""
    # An AI Gateway of yours, for its daily spending stop (docs/specs/ai-spend-stop.md). Cloudflare
    # refuses a name the account doesn't have, so nobody else gets ours.
    cloudflare_gateway: str = ""
    hosted_model: str = ""  # chosen by the key when empty
    gateway_url: str = ""  # the quality part. When set, it asks every model for us
    gateway_key: SecretStr = SecretStr("kazbek-on-this-computer")

    port: int = 8310
    hosts: list[str] = ["localhost", "127.0.0.1"]  # names the page may be opened under

    # For a public demo only. Both or neither: one alone would still let the free allowance run out.
    demo_per_visitor_hour: NonNegativeInt = 0
    demo_per_day: NonNegativeInt = 0
    visitor_header: str = ""

    @model_validator(mode="after")
    def _both_limits_or_none(self) -> Self:
        if bool(self.demo_per_visitor_hour) != bool(self.demo_per_day):
            message = "Set both DEMO_PER_VISITOR_HOUR and DEMO_PER_DAY, or neither."
            raise ValueError(message)
        return self

    @model_validator(mode="after")
    def _keys_that_fit(self) -> Self:
        if self.has_cloudflare != bool(self.cloudflare_account_id):
            message = "Set both CLOUDFLARE_API_TOKEN and CLOUDFLARE_ACCOUNT_ID, or neither."
            raise ValueError(message)
        if self.hosted_model and not self.hosted().key:
            message = "HOSTED_MODEL has no key: @cf/ models need Cloudflare's, others Gemini's."
            raise ValueError(message)
        return self

    @property
    def has_cloudflare(self) -> bool:
        return bool(self.cloudflare_api_token.get_secret_value())

    @property
    def _through_the_gateway(self) -> dict[str, str]:
        return {"cf-aig-gateway-id": self.cloudflare_gateway} if self.cloudflare_gateway else {}

    @property
    def cloudflare_headers(self) -> dict[str, str]:
        key = self.cloudflare_api_token.get_secret_value()
        return {"Authorization": f"Bearer {key}"} | self._through_the_gateway

    def _model_for_the_key(self) -> str:
        only_cloudflare = self.has_cloudflare and not self.gemini_api_key.get_secret_value()
        return _GEMMA if only_cloudflare else _GEMINI_MODEL

    def hosted(self, model: str | None = None) -> ChatModel:
        name = model or self.hosted_model or self._model_for_the_key()
        if name.startswith("@cf/"):
            url = _CLOUDFLARE.format(self.cloudflare_account_id)
            key = self.cloudflare_api_token.get_secret_value()
            return ChatModel(
                name,
                url,
                timeout=_THINKING_TIMEOUT if name in THINKS else _CLOUDFLARE_TIMEOUT,
                key=key,
                options=OWN_WORDS.get(name, NO_THINKING),
                price=PRICES.get(name),
                headers=self._through_the_gateway,
                thinks=THINKS.get(name, 0),
            )
        key = self.gemini_api_key.get_secret_value()
        return ChatModel(name, _GEMINI, timeout=20, key=key, price=PRICES.get(name))

    @property
    def google_reads(self) -> bool:
        """Google may read what its free tier gets, so the page has to say so."""
        return any(model.base_url == _GEMINI for model in self.answering())

    @property
    def gateway(self) -> Gateway | None:
        return Gateway(self.gateway_url, self.gateway_key) if self.gateway_url else None

    def answering(self) -> list[ChatModel]:
        """The gateway, or the hosted models there are keys for. None: the program stops."""
        if self.gateway:
            return [self.gateway.model()]
        first = self.hosted()
        other = self.hosted(_GEMINI_MODEL if first.name.startswith("@cf/") else _GEMMA)
        return [model for model in (first, other) if model.key]
