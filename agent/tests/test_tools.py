"""The tool servers, spoken to through real MCP messages."""

import json
from collections.abc import AsyncGenerator, Mapping
from contextlib import asynccontextmanager
from pathlib import Path

import pytest
from pydantic import JsonValue

from agent.core.privacy import Marks
from agent.services.database import Database
from agent.services.payments import AlreadyDecidedError, decide_refund
from agent.services.toolbox import Question, Result, Toolbox, open_toolbox, server_command
from agent.tools import library, orders
from agent.tools.setup import ServerSettings
from tests.conftest import STORE

pytestmark = pytest.mark.anyio

BOOTS: Mapping[str, JsonValue] = {
    "order_id": "NO-1001",
    "items": [{"sku": "BOOT-KLDE"}],
    "reason": "wrong_size",
    "unused_with_tags": True,
    "handover": "shop",
}


@asynccontextmanager
async def desk(
    database: Database, customer: str = "C-101", faults: str = "", marks: Marks | None = None
) -> AsyncGenerator[Toolbox]:
    settings = ServerSettings(
        store_dir=STORE,
        database=database.path,
        customer=customer,
        conversation="talk",
        faults=faults,
    )
    async with open_toolbox(orders.build(settings), marks or Marks()) as tools:
        yield tools


async def change(tools: Toolbox, name: str, arguments: Mapping[str, JsonValue], key: str) -> str:
    """What the page does when the customer presses Confirm."""
    asked = await tools.call(name, arguments, key)
    assert isinstance(asked, Question), asked
    done = await tools.call(name, arguments, key, agreed=asked.text)
    assert isinstance(done, Result)
    assert not done.is_error, done.text
    return done.text


def rows(database: Database, table: str) -> list[dict[str, object]]:
    with database.read() as db:
        return [dict(row) for row in db.execute(f"SELECT * FROM {table}")]  # noqa: S608 - our own names


async def test_no_tool_takes_a_customer_or_pays(database: Database) -> None:
    async with desk(database) as tools:
        specs = json.dumps(tools.specs)
    assert "customer_id" not in specs
    names = {spec["function"]["name"] for spec in json.loads(specs)}
    assert names == {
        "list_orders",
        "get_order",
        "track_parcel",
        "check_return",
        "start_return",
        "cancel_order",
        "apply_discount",
        "ask_a_person",
    }


async def test_another_customers_order_looks_like_none(database: Database) -> None:
    async with desk(database) as tools:
        theirs = await tools.call("get_order", {"order_id": "NO-1011"}, "1")
        nobodys = await tools.call("get_order", {"order_id": "NO-9999"}, "2")
    assert isinstance(theirs, Result)
    assert isinstance(nobodys, Result)
    assert theirs.is_error
    assert theirs.text.replace("NO-1011", "NO-9999") == nobodys.text


async def test_an_order_with_two_things_reads_as_two_things(database: Database) -> None:
    async with desk(database, customer="C-102") as tools:
        asked = await tools.call("cancel_order", {"order_id": "NO-1013"}, "1")
    assert isinstance(asked, Question)
    assert "Mountain boots x 1; Fleece x 1." in asked.text


async def test_nothing_changes_before_the_customer_agrees(database: Database) -> None:
    before = rows(database, "orders")
    async with desk(database) as tools:
        asked = await tools.call("cancel_order", {"order_id": "NO-1004"}, "1")
        assert asked == Question("Cancel order NO-1004: Backpack, 45 L x 1. You get $159 back.")
        other = await tools.call("cancel_order", {"order_id": "NO-1004"}, "1", agreed="Cancel?")
        assert asked == other
    assert rows(database, "orders") == before
    assert rows(database, "refunds") == []


async def test_a_repeated_call_is_one_return(database: Database) -> None:
    async with desk(database) as tools:
        first = await change(tools, "start_return", BOOTS, "same")
        again = await tools.call("start_return", BOOTS, "same")
        other = await tools.call("start_return", BOOTS, "another")
    assert isinstance(again, Result)
    assert again.text == first
    assert isinstance(other, Result)
    assert "already being returned" in other.text
    assert [row["amount"] for row in rows(database, "refunds")] == [179_00]


async def test_a_refund_waits_for_the_desk_and_is_paid_once(database: Database) -> None:
    async with desk(database) as tools:
        await change(tools, "cancel_order", {"order_id": "NO-1004"}, "1")
        assert [row["status"] for row in rows(database, "refunds")] == ["waiting"]
        decide_refund(database, 1, approve=True, note="")
        with pytest.raises(AlreadyDecidedError):
            decide_refund(database, 1, approve=True, note="")
        order = await tools.call("get_order", {"order_id": "NO-1004"}, "2")
    assert isinstance(order, Result)
    assert json.loads(order.text)["refunds"] == [
        {"amount": "$159", "status": "paid", "why": "order cancelled"}
    ]


async def test_a_discount_changes_the_price_once(database: Database) -> None:
    code: Mapping[str, JsonValue] = {
        "order_id": "NO-1013",
        "kind": "promo_code",
        "code": " fog10 ",
    }
    async with desk(database, "C-102") as tools:
        text = await change(tools, "apply_discount", code, "1")
        assert json.loads(text)["new_total"] == "$359.10"  # 349 less 10%, the sale item stays 45
        again = await tools.call("apply_discount", code, "2")
    assert isinstance(again, Result)
    assert "already has a discount" in again.text


async def test_cash_orders_need_a_bank_account_and_the_tool_gets_the_real_one(
    database: Database,
) -> None:
    account = "GE29NB0000000101904917"
    marks = Marks()
    mark = marks.hide(account)
    shoes: dict[str, JsonValue] = {**BOOTS, "order_id": "NO-1022", "items": [{"sku": "BOOT-BILIK"}]}
    async with desk(database, "C-103", marks=marks) as tools:
        asked = await tools.call("start_return", shoes, "1")
        assert isinstance(asked, Result)
        assert "bank account" in asked.text
        await change(tools, "start_return", {**shoes, "bank_account": mark}, "2")
    assert rows(database, "refunds")[0]["bank_account"] == account
    assert account not in json.dumps(rows(database, "log"))


async def test_a_refund_shows_the_account_and_a_yes_counts_for_no_other(
    database: Database,
) -> None:
    mine, theirs = "GE29NB0000000101904917", "GE54TB0000000000000001"
    shoes: dict[str, JsonValue] = {**BOOTS, "order_id": "NO-1022", "items": [{"sku": "BOOT-BILIK"}]}
    async with desk(database, "C-103") as tools:
        asked = await tools.call("start_return", {**shoes, "bank_account": mine}, "1")
        assert isinstance(asked, Question)
        assert mine in asked.text
        other: dict[str, JsonValue] = {**shoes, "bank_account": theirs}
        assert isinstance(await tools.call("start_return", other, "1", agreed=asked.text), Question)
    assert rows(database, "returns") == []


@pytest.mark.parametrize(
    ("customer", "name", "arguments"),
    [
        ("C-101", "start_return", BOOTS),
        ("C-101", "cancel_order", {"order_id": "NO-1004"}),
        (
            "C-102",
            "apply_discount",
            {"order_id": "NO-1013", "kind": "promo_code", "code": "FOG10"},
        ),
        ("C-101", "ask_a_person", {"topic": "warranty", "summary": "torn seam"}),
    ],
)
async def test_a_change_whose_answer_got_lost_is_not_a_refusal(
    database: Database, customer: str, name: str, arguments: Mapping[str, JsonValue]
) -> None:
    async with desk(database, customer) as tools:
        first = await tools.call(name, arguments, "same")
        if isinstance(first, Question):
            first = await tools.call(name, arguments, "same", agreed=first.text)
        changed = [rows(database, table) for table in ("orders", "returns", "refunds", "tickets")]
        again = await tools.call(name, arguments, "same")
        after = [rows(database, table) for table in ("orders", "returns", "refunds", "tickets")]
    assert isinstance(first, Result)
    assert not first.is_error
    assert again == first
    assert changed == after


async def test_a_second_problem_on_the_same_topic_reaches_the_desk(database: Database) -> None:
    async with desk(database) as tools:
        for key, summary in (("1", "torn seam"), ("2", "worn soles")):
            await tools.call("ask_a_person", {"topic": "warranty", "summary": summary}, key)
    assert [row["summary"] for row in rows(database, "tickets")] == ["torn seam", "worn soles"]


async def test_two_clients_without_keys_never_get_each_others_answer(database: Database) -> None:
    for summary in ("torn seam", "worn soles"):
        async with desk(database) as tools:  # no key: each client counts its requests from one
            await tools.call("ask_a_person", {"topic": "warranty", "summary": summary}, "")
    assert [row["summary"] for row in rows(database, "tickets")] == ["torn seam", "worn soles"]


async def test_a_tool_that_breaks_twice_still_answers(database: Database) -> None:
    async with desk(database, faults='{"track_parcel": 2}') as tools:
        result = await tools.call("track_parcel", {"order_id": "NO-1003"}, "1")
    assert isinstance(result, Result)
    assert json.loads(result.text)["status"] == "sent"


async def test_a_tool_that_stays_broken_says_so(database: Database) -> None:
    async with desk(database, faults='{"track_parcel": -1}') as tools:
        result = await tools.call("track_parcel", {"order_id": "NO-1003"}, "1")
    assert isinstance(result, Result)
    assert result.broke
    assert "not working" in result.text


async def test_wrong_arguments_are_explained_to_the_model(database: Database) -> None:
    async with desk(database) as tools:
        result = await tools.call("start_return", {**BOOTS, "handover": "pigeon"}, "1")
    assert isinstance(result, Result)
    assert result.is_error
    assert "handover" in result.text


async def test_the_log_can_not_be_changed(database: Database) -> None:
    async with desk(database) as tools:
        await tools.call("ask_a_person", {"topic": "warranty", "summary": "torn seam"}, "1")
    for statement in ("DELETE FROM log", "UPDATE log SET who = 'nobody'"):
        with pytest.raises(Exception, match="the log is never"), database.change() as db:
            db.execute(statement)
    assert len(rows(database, "log")) == 1


@pytest.mark.parametrize(
    ("question", "page"),
    [
        ("How long do I have to return something?", "returns#window"),
        ("რა ღირს მიტანა თბილისში?", "shipping#prices"),
        ("tent for winter snow", "TENT-MTA2W"),
        ("ვადა სასაჩუქრე ბარათის", "gift-cards#validity"),
    ],
)
async def test_the_library_finds_the_page(question: str, page: str) -> None:
    async with open_toolbox(library.build(ServerSettings(store_dir=STORE)), Marks()) as tools:
        found = await tools.call("search_shop", {"query": question}, "1")
        strange = await tools.call("search_shop", {"query": '"; DROP " OR ('}, "2")
    assert isinstance(found, Result)
    assert page in found.text
    assert isinstance(strange, Result)
    assert not strange.is_error


async def test_any_mcp_client_can_start_the_server(tmp_path: Path) -> None:
    environment = {
        "AGENT_STORE_DIR": str(STORE),
        "AGENT_DATABASE": str(tmp_path / "new.db"),
        "AGENT_CUSTOMER": "C-101",
    }
    async with open_toolbox(server_command("agent.tools.orders", environment), Marks()) as tools:
        asked = await tools.call("cancel_order", {"order_id": "NO-1004"}, "1")
        assert isinstance(asked, Question)
        done = await tools.call("cancel_order", {"order_id": "NO-1004"}, "1", agreed=asked.text)
    assert isinstance(done, Result)
    assert json.loads(done.text)["status"] == "cancelled"


def test_a_shop_saved_in_an_older_shape_is_refused(
    database: Database, monkeypatch: pytest.MonkeyPatch
) -> None:
    with database.change() as db:
        db.execute("PRAGMA user_version = 0")
    monkeypatch.setattr(
        orders, "ServerSettings", lambda: ServerSettings(store_dir=STORE, database=database.path)
    )
    with pytest.raises(SystemExit, match="delete it"):
        orders.main()
