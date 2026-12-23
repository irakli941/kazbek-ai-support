"""Every setting the program reads, from the environment or agent/.env (see .env.example)."""

from pathlib import Path

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

from agent.services.chat_models import ChatModel
from agent.services.gateway import Gateway
from agent.services.host import NO_THINKING, OWN_WORDS

ROOT = Path(__file__).parents[3]
_GEMINI = "https://generativelanguage.googleapis.com/v1beta/openai"
_GEMMA = "@cf/google/gemma-4-26b-a4b-it"  # the live agent's better ones need the paid plan
_CLOUDFLARE = "https://api.cloudflare.com/client/v4/accounts/{}/ai/v1"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT / ".env", env_ignore_empty=True, extra="ignore")

    store_dir: Path = ROOT.parent / "store"
    visits_dir: Path = ROOT / ".cache" / "visits"
    keep_days: int = 90  # what the shop promises its customers (privacy#what)

    gateway_url: str = ""  # the quality part. When set, it asks every model for us
    gateway_key: SecretStr = SecretStr("kazbek-on-this-computer")
    gemini_api_key: SecretStr = SecretStr("")
    # Answers when there is no Gemini key, and measures: `agent.evals.run --model @cf/...`.
    cloudflare_api_token: SecretStr = SecretStr("")
    cloudflare_account_id: str = ""
    # An AI Gateway of yours, for its daily spending stop (docs/specs/ai-spend-stop.md). Cloudflare
    # refuses a name the account doesn't have, so nobody else gets ours.
    cloudflare_gateway: str = ""
    hosted_url: str = _GEMINI
    # Each hosted model has a free limit of its own, so the second one helps when the first is full.
    hosted_model: str = "gemini-3.5-flash-lite"
    hosted_backup: str = "gemini-3.1-flash-lite"

    agent_faults: str = ""  # breaks tools on purpose, see agent.tools.setup.breaks

    port: int = 8320
    hosts: list[str] = ["127.0.0.1", "localhost"]  # any other name in the address bar is refused

    def hosted(self, model: str | None = None) -> ChatModel:
        if model and model.startswith("@cf/"):
            return ChatModel(
                model,
                _CLOUDFLARE.format(self.cloudflare_account_id),
                timeout=30,
                turn_seconds=90,
                key=self.cloudflare_api_token.get_secret_value(),
                options=OWN_WORDS.get(model, NO_THINKING),
                headers={"cf-aig-gateway-id": self.cloudflare_gateway}
                if self.cloudflare_gateway
                else {},
            )
        key = self.gemini_api_key.get_secret_value()
        return ChatModel(
            model or self.hosted_model, self.hosted_url, timeout=30, turn_seconds=90, key=key
        )

    @property
    def gateway(self) -> Gateway | None:
        return Gateway(self.gateway_url, self.gateway_key) if self.gateway_url else None

    def models(self) -> list[ChatModel]:
        """The gateway, Google's two, or Cloudflare's one that its free plan runs. Without a key,
        none: the program says so."""
        if self.gateway:
            return [self.gateway.model()]
        if self.gemini_api_key.get_secret_value():
            return [self.hosted(), self.hosted(self.hosted_backup)]
        if self.cloudflare_api_token.get_secret_value() and self.cloudflare_account_id:
            chosen = self.hosted_model
            return [self.hosted(chosen if chosen.startswith("@cf/") else _GEMMA)]
        return []
