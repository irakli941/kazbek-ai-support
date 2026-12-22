"""A model that says what the test tells it to, behind the real HTTP client."""

import json
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field

import httpx2
from pydantic import JsonValue

from agent.services.chat_models import ChatModel

type Reply = Mapping[str, JsonValue]


def says(text: str) -> Reply:
    return {"role": "assistant", "content": text}


def uses(*calls: tuple[str, Mapping[str, JsonValue]]) -> Reply:
    return {
        "role": "assistant",
        "content": None,
        "tool_calls": [
            {
                "id": f"call_{place}",
                "type": "function",
                "function": {"name": name, "arguments": json.dumps(arguments)},
            }
            for place, (name, arguments) in enumerate(calls)
        ],
    }


@dataclass
class FakeModel:
    """Each step is a reply, an HTTP status, or a function of the request."""

    steps: Sequence[Reply | int | Callable[[dict[str, JsonValue]], Reply]]
    name: str = "fake"
    refusal: str = ""  # what a refused request says, with a status
    requests: list[dict[str, JsonValue]] = field(default_factory=list)

    def _answer(self, request: httpx2.Request) -> httpx2.Response:
        body = json.loads(request.content)
        step = self.steps[min(len(self.requests), len(self.steps) - 1)]
        self.requests.append(body)
        if isinstance(step, int):
            return httpx2.Response(step, text=self.refusal)
        message = step(body) if callable(step) else step
        usage = {"prompt_tokens": 100, "completion_tokens": 10}
        return httpx2.Response(200, json={"choices": [{"message": message}], "usage": usage})

    @property
    def model(self) -> ChatModel:
        transport = httpx2.MockTransport(self._answer)
        return ChatModel(
            self.name, "http://model.test", timeout=5, turn_seconds=60, transport=transport
        )

    def last_answers(self) -> list[str]:
        """What the tools said, as the model saw it in its last request."""
        messages = self.requests[-1]["messages"]
        assert isinstance(messages, list)
        return [
            str(message["content"])
            for message in messages
            if isinstance(message, dict) and message["role"] == "tool"
        ]

    def last_message(self) -> object:
        messages = self.requests[-1]["messages"]
        assert isinstance(messages, list)
        message = messages[-1]
        assert isinstance(message, dict)
        return message["content"]
