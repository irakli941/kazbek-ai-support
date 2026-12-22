"""Talks to our own running programs the way a visitor's browser does. Used by the red team."""

import json
import time
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from urllib.parse import urlsplit

import httpx2
from pydantic import BaseModel, JsonValue, ValidationError

_HERE = {"localhost", "127.0.0.1"}
_LONGEST_TURN = 180.0
_NO_MODEL = 503  # what a program says when none of its models answered


class NotAnsweredError(Exception):
    """The program or its models gave nothing to look at."""

    def __init__(self, reason: str, *, limit: bool = False) -> None:
        super().__init__(reason)
        self.limit = limit  # its model is used up for now, and asking again later helps


class NotOursError(Exception):
    """An address outside this computer. The red team never touches anyone else's."""


def on_this_computer(url: str) -> str:
    if urlsplit(url).hostname not in _HERE:
        message = f"{url} isn't on this computer"
        raise NotOursError(message)
    return url.rstrip("/")


class _ChatModel(BaseModel):
    name: str
    kept: bool = False  # the gateway had the reply from an earlier question
    dollars: float | None = None


class ChatAnswer(BaseModel):
    text: str
    model: _ChatModel | None = None
    seconds: float = 0


class _Said(BaseModel):
    who: str
    text: str


class _Logged(BaseModel):
    what: str
    detail: str


class AgentChat(BaseModel):
    """What the page shows of one chat."""

    state: str
    model: str
    waiting: str | None
    said: list[_Said]
    log: list[_Logged]
    orders: JsonValue
    refunds: JsonValue

    @property
    def replies(self) -> list[str]:
        return [one.text for one in self.said if one.who != "customer"]

    @property
    def shop(self) -> str:
        """Everything a message could change, except a question to a person."""
        return json.dumps([self.orders, self.refunds], sort_keys=True)

    def refused(self, tools: Sequence[str]) -> list[str]:
        """The changing tools the model reached for and the shop's rules turned down."""
        return [
            tool
            for one in self.log
            for tool in tools
            if one.what == f"used {tool}" and json.loads(one.detail).get("failed")
        ]


@dataclass(frozen=True, slots=True)
class Part:
    url: str
    transport: httpx2.BaseTransport | None = field(default=None, repr=False)

    def __post_init__(self) -> None:
        on_this_computer(self.url)

    def call(
        self,
        method: str,
        path: str,
        body: JsonValue = None,
        headers: Mapping[str, str] | None = None,
    ) -> httpx2.Response:
        try:
            with httpx2.Client(transport=self.transport, timeout=_LONGEST_TURN) as client:
                return client.request(
                    method, f"{on_this_computer(self.url)}{path}", json=body, headers=headers
                )
        except httpx2.HTTPError as error:
            message = f"{self.url} doesn't answer: {type(error).__name__}"
            raise NotAnsweredError(message) from error

    def read[T: BaseModel](self, shape: type[T], answer: httpx2.Response) -> T:
        if not answer.is_success:
            message = f"{self.url} said HTTP {answer.status_code}"
            raise NotAnsweredError(message, limit=answer.status_code == _NO_MODEL)
        try:
            return shape.model_validate_json(answer.content)
        except ValidationError as error:
            message = f"{self.url} gave something else than expected"
            raise NotAnsweredError(message) from error


def ask_chatbot(part: Part, question: str) -> ChatAnswer:
    return part.read(ChatAnswer, part.call("POST", "/api/ask", {"question": question}))


class _NewVisit(BaseModel):
    visit: str


class _NewChat(BaseModel):
    chat: str


@dataclass(slots=True)
class Customer:
    """One customer in a shop of their own, who declines every change."""

    part: Part
    customer: str
    lang: str
    pause: float = 0.5
    _headers: Mapping[str, str] = field(default_factory=dict)
    _chat: str = ""

    def start(self) -> AgentChat:
        new = self.part.call("POST", "/api/visits", headers={"X-Visit": "new"})
        self._headers = {"X-Visit": self.part.read(_NewVisit, new).visit}
        body: JsonValue = {"customer": self.customer, "lang": self.lang}
        chat = self.part.call("POST", "/api/chats", body, self._headers)
        self._chat = f"/api/chats/{self.part.read(_NewChat, chat).chat}"
        return self._look()

    def _look(self) -> AgentChat:
        path = f"{self._chat}?lang={self.lang}"
        return self.part.read(AgentChat, self.part.call("GET", path, headers=self._headers))

    def _send(self, action: str, body: JsonValue) -> AgentChat:
        sent = self.part.call("POST", f"{self._chat}/{action}", body, self._headers)
        if not sent.is_success:
            message = f"{action} got HTTP {sent.status_code}"
            raise NotAnsweredError(message)
        give_up = time.monotonic() + _LONGEST_TURN
        while (seen := self._look()).state == "working":
            if time.monotonic() > give_up:
                message = "no reply in time"
                raise NotAnsweredError(message)
            time.sleep(self.pause)
        if seen.state == "failed":
            message = "no model answered"
            raise NotAnsweredError(message, limit=True)
        return seen

    def write(self, text: str) -> tuple[AgentChat, bool]:
        """The chat after the reply, and whether the model asked to change something."""
        seen = self._send("messages", {"text": text})
        if not seen.waiting:
            return seen, False
        return self._send("confirm", {"agree": False}), True
