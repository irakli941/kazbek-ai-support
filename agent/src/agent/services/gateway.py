"""The quality part, when it is set up: it asks the models for us and checks what people saw."""

import logging
from dataclasses import dataclass, field

import httpx2
from pydantic import JsonValue, SecretStr

from agent.services.chat_models import ChatModel
from agent.services.conversations import Conversation

_log = logging.getLogger(__name__)
_SOURCES, _LONGEST = 60, 20_000  # the most the gateway takes


@dataclass(frozen=True, slots=True)
class Gateway:
    url: str
    key: SecretStr
    transport: httpx2.AsyncBaseTransport | None = field(default=None, repr=False)

    def model(self) -> ChatModel:
        """Waits longer than the gateway may take: three hosted models in turn, then the local."""
        key = self.key.get_secret_value()
        return ChatModel(
            "agent",
            f"{self.url}/v1",
            timeout=240,
            turn_seconds=300,
            key=key,
            about={},
            transport=self.transport,
        )

    async def tell(self, talk: Conversation, answer: str) -> None:
        """What the customer saw, with marks for personal data, and what the tools had said. A judge
        compares the two. Losing one loses only a statistic."""
        said = [str(one["content"]) for one in talk.messages if one.get("role") == "tool"]
        outcome: JsonValue = {
            "id": f"{talk.id}.{talk.turn}",
            "conversation": talk.id,
            "route": "agent",
            "lang": talk.lang,
            "kind": "answer" if answer else "failed",
            "answer": answer,
            "sources": [text[:_LONGEST] for text in said[-_SOURCES:]],
        }
        headers = {"Authorization": f"Bearer {self.key.get_secret_value()}"}
        try:
            async with httpx2.AsyncClient(transport=self.transport, timeout=5) as client:
                sent = await client.post(f"{self.url}/v1/outcomes", json=outcome, headers=headers)
                sent.raise_for_status()
        except httpx2.HTTPError as error:
            _log.warning("the gateway wasn't told: %s", type(error).__name__)
