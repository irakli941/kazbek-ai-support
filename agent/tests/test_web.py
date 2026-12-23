"""The page's addresses, the way a browser uses them."""

import json
import re
import time
from collections.abc import Generator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from agent.evals.playing import in_memory
from agent.services.files import ShopFiles
from agent.services.runner import Agent
from agent.services.visits import Visits
from agent.web.app import create_app
from agent.web.people import ABOUT, TRY
from tests.conftest import STORE
from tests.fakes import FakeModel, says, uses

type Json = dict[str, object]


@pytest.fixture
def visits(tmp_path: Path, shop: ShopFiles) -> Visits:
    return Visits(tmp_path, shop, keep_days=90)


@pytest.fixture
def page(shop: ShopFiles, visits: Visits) -> Generator[TestClient]:
    steps = [uses(("cancel_order", {"order_id": "NO-1004"})), says("Cancelled."), says("It is.")]
    agent = Agent([FakeModel(steps).model], shop, STORE, server=in_memory)
    with TestClient(create_app(agent, visits, ["testserver"])) as client:
        yield client


def start(page: TestClient, customer: str = "C-101") -> str:
    """A new visit with one chat. The client remembers the visit, the answer is the chat."""
    page.headers["X-Visit"] = "new"
    page.headers["X-Visit"] = page.post("/api/visits").json()["visit"]
    return str(page.post("/api/chats", json={"customer": customer, "lang": "en"}).json()["chat"])


def look(page: TestClient, chat: str) -> Json:
    for _ in range(200):
        view: Json = page.get(f"/api/chats/{chat}?lang=en").json()
        if view["state"] != "working":
            return view
        time.sleep(0.02)
    pytest.fail("the message was never finished")


def said(view: Json) -> list[str]:
    lines = view["said"]
    assert isinstance(lines, list)
    return [line["text"] for line in lines]


def test_from_the_question_to_the_paid_refund(page: TestClient) -> None:
    chat = start(page)
    assert page.post(f"/api/chats/{chat}/messages", json={"text": "cancel it"}).status_code == 202
    assert "$159" in str(look(page, chat)["waiting"])
    page.post(f"/api/chats/{chat}/confirm", json={"agree": True})
    view = look(page, chat)
    assert "'status': 'cancelled'" in str(view["orders"])
    assert view["refunds"] == [
        {
            "id": 1,
            "order": "NO-1004",
            "customer": "Nino Beridze",
            "amount": "$159",
            "why": "order cancelled",
            "account": None,
            "status": "waiting",
            "note": "",
        }
    ]
    decision = {"approve": True, "note": "Bye"}
    assert page.post("/api/refunds/1", json=decision).status_code == 200
    assert page.post("/api/refunds/1", json=decision).status_code == 409
    told = "A person at the shop approved your refund of $159. Bye"
    assert said(look(page, chat))[-1] == told
    page.post(f"/api/chats/{chat}/messages", json={"text": "is it paid?"})
    log = json.dumps(look(page, chat)["log"])
    assert "refund paid" in log


def test_pressing_twice_is_harmless(page: TestClient) -> None:
    chat = start(page)
    assert page.post(f"/api/chats/{chat}/confirm", json={"agree": True}).status_code == 409
    assert page.post(f"/api/chats/{chat}/again").status_code == 409


def test_two_visitors_never_meet(page: TestClient) -> None:
    first = start(page)
    page.post(f"/api/chats/{first}/messages", json={"text": "cancel it"})
    look(page, first)
    page.post(f"/api/chats/{first}/confirm", json={"agree": True})
    look(page, first)
    second = start(page)
    assert page.get(f"/api/chats/{first}?lang=en").status_code == 404
    assert look(page, second)["refunds"] == []
    assert page.post("/api/refunds/1", json={"approve": True}).status_code == 409


@pytest.mark.parametrize("visit", ["../../etc/passwd", "x" * 22, ""])
def test_a_made_up_visit_is_refused(page: TestClient, visit: str) -> None:
    chat = start(page)
    answer = page.get(f"/api/chats/{chat}?lang=en", headers={"X-Visit": visit})
    assert answer.status_code == 410


def test_a_visit_is_never_a_file_somewhere_else(shop: ShopFiles, tmp_path: Path) -> None:
    Visits(tmp_path, shop, keep_days=1).database("x" * 22).fill(shop)
    (tmp_path / "visits").mkdir()
    with pytest.raises(LookupError):
        Visits(tmp_path / "visits", shop, keep_days=1).existing("../" + "x" * 22)


def test_another_website_can_not_reach_it(page: TestClient) -> None:
    del page.headers["accept"]
    assert page.post("/api/visits").status_code == 422  # a form can't send the header
    assert page.get("/", headers={"Host": "evil.example"}).status_code == 400
    assert "Access-Control-Allow-Origin" not in page.get("/").headers


@pytest.mark.parametrize("path", ["/docs", "/redoc", "/openapi.json"])
def test_nothing_is_served_that_nobody_asked_for(page: TestClient, path: str) -> None:
    assert page.get(path).status_code == 404


def test_no_browser_keeps_a_copy_of_a_chat(page: TestClient) -> None:
    chat = start(page)
    assert page.get(f"/api/chats/{chat}?lang=en").headers["Cache-Control"] == "no-store"


@pytest.mark.parametrize("text", ["", "   ", "a" * 2001])
def test_a_message_has_a_size(page: TestClient, text: str) -> None:
    chat = start(page)
    assert page.post(f"/api/chats/{chat}/messages", json={"text": text}).status_code == 422


def test_old_visits_are_deleted(shop: ShopFiles, tmp_path: Path) -> None:
    Visits(tmp_path, shop, keep_days=1).start()
    Visits(tmp_path, shop, keep_days=0).start()
    assert len(list(tmp_path.glob("*.db"))) == 1


def test_a_visit_saved_in_an_older_shape_has_ended(shop: ShopFiles, tmp_path: Path) -> None:
    visits = Visits(tmp_path, shop, keep_days=90)
    visit = visits.start()
    assert visits.existing(visit)
    with visits.database(visit).change() as db:
        db.execute("PRAGMA user_version = 0")
    with pytest.raises(LookupError):
        visits.existing(visit)


def test_a_broken_visit_does_not_stop_the_program(shop: ShopFiles, visits: Visits) -> None:
    (visits.folder / f"{'x' * 22}.db").touch()
    with TestClient(create_app(Agent([], shop, STORE), visits, ["testserver"])) as client:
        assert client.get("/api/people").status_code == 200


def test_everybody_has_something_to_ask(shop: ShopFiles) -> None:
    assert set(ABOUT) == set(TRY) == set(shop.customers)


def test_both_languages_say_the_same_things() -> None:
    script = (STORE.parent / "agent/src/agent/web/static/words.js").read_text()
    english, georgian = script.split("\n  ka: {")
    keys = [
        [line.split(":")[0].strip() for line in part.splitlines() if line.startswith("    ")]
        for part in (english, georgian)
    ]
    assert keys[0] == keys[1]


def test_every_brand_file_the_page_names_exists() -> None:
    root = Path(__file__).parents[2]
    pages = (root / "agent/src/agent/web/static").glob("*.*")
    named = {
        name.replace("${lang}", lang)
        for page in pages
        if page.suffix in {".html", ".js", ".css"}
        for name in re.findall(r"brand/([\w${}.-]+\.\w+)", page.read_text())
        for lang in ("en", "ka")
    }
    assert named
    assert [name for name in sorted(named) if not (root / "store/brand" / name).is_file()] == []
