"""The quality part, when it is set up: it asks the models for us and checks what people saw."""

import logging
from dataclasses import dataclass, field

import httpx
from pydantic import BaseModel, SecretStr, ValidationError

from chatbot.core.answers import Checked
from chatbot.core.passages import Lang
from chatbot.services.chat_models import ChatModel

LOG = logging.getLogger(__name__)
# Longer than the gateway may take: two hosted models in turn, then the local one.
_PATIENCE = 160


class _About(BaseModel):
    google_reads: bool


@dataclass(frozen=True, slots=True)
class Gateway:
    url: str
    key: SecretStr
    transport: httpx.BaseTransport | None = field(default=None, repr=False)

    def model(self) -> ChatModel:
        key = self.key.get_secret_value()
        return ChatModel(
            "chatbot", f"{self.url}/v1", _PATIENCE, key=key, about={}, transport=self.transport
        )

    def _client(self) -> httpx.Client:
        headers = {"Authorization": f"Bearer {self.key.get_secret_value()}"}
        return httpx.Client(transport=self.transport, timeout=5, headers=headers)

    def google_reads(self) -> bool:
        """Yes when it can't be asked: better a warning too many than a promise we don't keep."""
        try:
            with self._client() as client:
                answer = client.get(f"{self.url}/v1/about").raise_for_status()
            return _About.model_validate_json(answer.content).google_reads
        except (httpx.HTTPError, ValidationError) as error:
            LOG.warning("the gateway didn't say who reads: %s", type(error).__name__)
            return True

    def tell(self, asked_as: str, lang: Lang, seen: Checked) -> None:
        """What the person saw, so that a judge can check it. Losing one loses only a statistic."""
        outcome = {
            "id": asked_as,
            "conversation": asked_as,
            "route": "chatbot",
            "lang": lang,
            "kind": seen.kind,
            "answer": seen.text,
            "sources": [f"{p.page}: {p.heading}\n{p.text}" for p in seen.sources],
        }
        try:
            with self._client() as client:
                client.post(f"{self.url}/v1/outcomes", json=outcome).raise_for_status()
        except httpx.HTTPError as error:
            LOG.warning("the gateway wasn't told: %s", type(error).__name__)
