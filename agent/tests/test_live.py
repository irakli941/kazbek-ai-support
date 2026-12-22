"""The agent as the free host runs it: the host's models, the tools in memory, the demo's limits."""

import json
import sqlite3
import time
from collections import Counter
from collections.abc import Generator, Mapping
from dataclasses import dataclass, field
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pydantic import JsonValue

from agent.live import (
    NEW_VISITS_A_DAY,
    NEW_VISITS_AN_HOUR,
    PER_VISITOR_HOUR,
    Gate,
    happened,
    shop_files,
    visit_page,
)
from agent.services.chat_models import read_reply
from agent.services.database import Database, write_log
from agent.services.files import ShopFiles
from agent.services.host import (
    DOLLARS_A_DAY,
    MODELS,
    NO_THINKING,
    HostError,
    cost,
    openai_shaped,
)
from agent.services.library import Library
from tests.conftest import STORE
from tests.fakes import Reply, says, uses
from tests.test_web import look, said, start

GEMMA = MODELS[0]
type Json = Mapping[str, JsonValue]


@dataclass
class Host:
    """The host's models: each call takes the next step, or fails when a step is an error."""

    steps: list[Reply | HostError]
    asked: list[tuple[str, Json]] = field(default_factory=list)

    async def run(self, model: str, body: Json) -> Json:
        self.asked.append((model, body))
        step = self.steps.pop(0) if len(self.steps) > 1 else self.steps[0]
        if isinstance(step, HostError):
            raise step
        return {
            "choices": [{"message": dict(step)}],
            "usage": {"prompt_tokens": 900, "completion_tokens": 40},
        }


def page(tmp_path: Path, host: Host) -> Generator[TestClient]:
    with TestClient(visit_page(STORE, tmp_path, host.run)) as client:
        yield client


@pytest.fixture
def cancels(tmp_path: Path) -> Generator[tuple[TestClient, Host]]:
    host = Host(
        [uses(("cancel_order", {"order_id": "NO-1004"})), says("Cancelled."), says("Done.")]
    )
    for client in page(tmp_path, host):
        yield client, host


def test_the_whole_cancel_and_refund_runs_on_the_hosts_models(
    cancels: tuple[TestClient, Host],
) -> None:
    client, host = cancels
    chat = start(client)
    client.post(f"/api/chats/{chat}/messages", json={"text": "cancel my backpack"})
    assert "420 GEL" in str(look(client, chat)["waiting"])
    client.post(f"/api/chats/{chat}/confirm", json={"agree": True})
    view = look(client, chat)
    assert "'status': 'cancelled'" in str(view["orders"])
    assert client.post("/api/refunds/1", json={"approve": True, "note": ""}).status_code == 200
    assert {model for model, _ in host.asked} == {GEMMA}
    assert all(
        body["chat_template_kwargs"] == NO_THINKING["chat_template_kwargs"]
        for _, body in host.asked
    )
    assert "Cancelled." in said(view)


def test_a_used_up_model_hands_over_to_the_next(tmp_path: Path) -> None:
    host = Host(
        [HostError("4006: used up your daily free allocation", used_up=True), says("Hello.")]
    )
    for client in page(tmp_path, host):
        chat = start(client)
        client.post(f"/api/chats/{chat}/messages", json={"text": "hi"})
        assert said(look(client, chat))[-1] == "Hello."
    assert [model for model, _ in host.asked] == [GEMMA, MODELS[1]]


@pytest.fixture
def gate() -> Generator[Gate]:
    db = sqlite3.connect(":memory:")
    yield Gate(lambda query, *values: db.execute(query, values).fetchall())
    db.close()


MESSAGE = "/api/chats/abc/messages"


def test_a_visitor_has_six_messages_an_hour_whatever_the_visit(gate: Gate) -> None:
    for _ in range(PER_VISITOR_HOUR):
        assert gate.take("POST", MESSAGE, "2a00:1:2:3::1", 0) is None
    refused = gate.take("POST", "/api/chats/other/confirm", "2a00:1:2:3::99", 10)
    assert refused is not None
    assert (refused.status, refused.detail, refused.retry_after) == (
        429,
        "demo limit reached",
        3_591,
    )
    assert gate.take("POST", MESSAGE, "10.0.0.1", 10) is None
    assert gate.take("GET", "/api/chats/abc?lang=en", "2a00:1:2:3::1", 10) is None
    assert gate.take("POST", "/api/refunds/1", "2a00:1:2:3::1", 10) is None
    assert gate.take("POST", MESSAGE, "2a00:1:2:3::1", 3_600) is None


def test_the_day_has_a_hundred_new_visits(gate: Gate) -> None:
    for visitor in range(NEW_VISITS_A_DAY):
        assert gate.take("POST", "/api/visits", f"10.0.{visitor}.1", 0) is None
    assert gate.take("POST", "/api/visits", "10.9.9.9", 0) is not None
    assert gate.take("POST", "/api/visits", "10.9.9.9", 86_400) is None


def test_past_the_days_dollars_nothing_more_starts_until_midnight(gate: Gate) -> None:
    gate.spend(0, DOLLARS_A_DAY)
    refused = gate.take("POST", MESSAGE, "10.0.0.1", 3_600)
    assert refused is not None
    assert refused.retry_after == 86_400 - 3_600 + 1
    assert gate.take("POST", MESSAGE, "10.0.0.1", 86_400) is None


def test_what_a_call_costs_errs_high() -> None:
    reported = cost(GEMMA, {}, {"usage": {"prompt_tokens": 1_000_000, "completion_tokens": 0}})
    assert reported == pytest.approx(0.1, rel=0.01)
    unknown = cost(
        GEMMA, {"m": "a" * 3_000, "max_tokens": 1_500}, {"usage": {"prompt_tokens": None}}
    )
    assert unknown == pytest.approx((1_000 * 0.1 + 1_500 * 0.3) / 1_000_000, rel=0.02)
    assert cost("@cf/some/new-model", {}, {}) == DOLLARS_A_DAY


def test_a_page_starts_in_a_moment() -> None:
    started = time.perf_counter()
    visit_page(STORE, Path("/nonexistent"), Host([says("x")]).run)
    assert time.perf_counter() - started < 2


def test_a_message_cut_off_when_the_host_stopped_can_be_sent_again(tmp_path: Path) -> None:
    host = Host([says("Hello.")])
    for client in page(tmp_path, host):
        chat = start(client)
        visit = client.headers["X-Visit"]
    database = Database(tmp_path / f"{visit}.db")
    with database.change() as db:
        db.execute("UPDATE conversations SET body = json_set(body, '$.state', 'working')")
    for client in page(tmp_path, host):
        client.headers["X-Visit"] = visit
        assert look(client, chat)["state"] == "failed"


def test_the_hosts_older_shape_reads_as_the_usual_one() -> None:
    older: Json = {
        "response": None,
        "tool_calls": [{"name": "list_orders", "arguments": {"x": "ა"}}],
    }
    assert openai_shaped(older)["choices"] == [
        {
            "message": {
                "role": "assistant",
                "content": None,
                "tool_calls": [
                    {
                        "id": "call_0",
                        "type": "function",
                        "function": {"name": "list_orders", "arguments": '{"x": "ა"}'},
                    }
                ],
            }
        }
    ]
    assert openai_shaped({"response": "Hi."})["choices"] == [
        {"message": {"role": "assistant", "content": "Hi."}}
    ]


def test_a_path_written_in_percent_signs_is_counted_all_the_same(gate: Gate) -> None:
    for _ in range(PER_VISITOR_HOUR):
        assert gate.take("POST", "/api/chats/abc/%6Dessages", "10.0.0.1", 0) is None
    assert gate.take("POST", MESSAGE, "10.0.0.1", 0) is not None


def test_one_visitor_cant_take_the_days_new_visits(gate: Gate) -> None:
    for _ in range(NEW_VISITS_AN_HOUR):
        assert gate.take("POST", "/api/visits", "10.0.0.1", 0) is None
    assert gate.take("POST", "/api/visits", "10.0.0.1", 0) is not None
    assert gate.take("POST", "/api/visits", "10.0.0.2", 0) is None


def test_the_packed_shop_has_the_help_pages_the_library_searches(tmp_path: Path) -> None:
    for name, text in shop_files(STORE).items():
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / name).write_text(text)
    question = "How many days do I have to return boots?"
    packed, whole = Library(tmp_path), Library(STORE)
    try:
        assert packed.search(question) == whole.search(question)
        assert packed.search(question)
    finally:
        packed.close()
        whole.close()
    assert any("docs/en/" in name for name in shop_files(STORE))


def test_arguments_sent_as_text_are_kept_as_they_are() -> None:
    older: Json = {"tool_calls": [{"name": "get_order", "arguments": '{"order_id": "NO-1"}'}]}
    reply = read_reply(json.dumps(openai_shaped(older)), GEMMA, 1)
    assert [(call.function.name, call.function.arguments) for call in reply.calls] == [
        ("get_order", '{"order_id": "NO-1"}')
    ]
    assert read_reply(json.dumps(openai_shaped({"response": "Hi."})), GEMMA, 1).text == "Hi."


def test_a_copy_of_the_whole_database_has_the_last_change(tmp_path: Path) -> None:
    host = Host([says("Hello.")])
    for client in page(tmp_path, host):
        chat = start(client)
        client.post(f"/api/chats/{chat}/messages", json={"text": "hi"})
        look(client, chat)
        visit = client.headers["X-Visit"]
    copy = tmp_path / "copy" / f"{visit}.db"
    copy.parent.mkdir()
    copy.write_bytes(Database(tmp_path / f"{visit}.db").whole())
    for client in page(copy.parent, host):
        client.headers["X-Visit"] = visit
        assert said(look(client, chat)) == ["hi", "Hello."]


def test_the_days_numbers_come_from_the_visits_logs(
    cancels: tuple[TestClient, Host], tmp_path: Path, gate: Gate
) -> None:
    client, _ = cancels
    chat = start(client)
    client.post(f"/api/chats/{chat}/messages", json={"text": "cancel my backpack"})
    look(client, chat)
    client.post(f"/api/chats/{chat}/confirm", json={"agree": True})
    look(client, chat)
    client.post("/api/refunds/1", json={"approve": True, "note": ""})
    database = Database(tmp_path / f"{client.headers['X-Visit']}.db")
    last, counts = happened(database, 0)
    assert counts == {"answered": 1, "refunds": 1}
    assert happened(database, last) == (last, {})
    gate.count(counts, 0)
    gate.count(Counter({"stopped": 2}), 10)
    gate.spend(10, 0.012345)
    assert gate.today(20) == {
        "day": "1970-01-01",
        "answered": 1,
        "refunds": 1,
        "stopped": 2,
        "dollars": 0.0123,
    }
    assert gate.today(86_400)["answered"] == 0


def test_the_shops_rules_saying_no_is_a_stop_and_the_customers_no_is_not(
    tmp_path: Path, shop: ShopFiles
) -> None:
    database = Database(tmp_path / "v.db")
    database.fill(shop)
    with database.change() as db:
        for what, detail in [
            ("used start_return", {"failed": True, "result": "Too late: 30 days have passed."}),
            (
                "used cancel_order",
                {"failed": True, "result": "The customer said no. Nothing was changed."},
            ),
            ("used list_orders", {"failed": False, "result": "[]"}),
            ("used list_orders", {"failed": True, "broke": True, "result": "Timed out."}),
            ("repeated call refused", {"tool": "x"}),
        ]:
            write_log(db, "c1", "agent", what, detail)
    assert happened(database, 0)[1] == {"stopped": 2}
