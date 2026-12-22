"""The page's addresses, the way a browser uses them."""

import re
from collections.abc import Sequence
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from chatbot.core.hits import Hit, Places
from chatbot.core.latin import LatinGeorgian
from chatbot.core.passages import Lang, Passage
from chatbot.services.assistant import Assistant
from chatbot.services.chat_models import ChatModel, Price
from chatbot.services.settings import Settings
from chatbot.web.app import create_app

PRICE = Passage("ship#price", "en", "Delivery", "Price", "It costs 8 GEL.", ("ship#price",))
TIME = Passage("ship#time", "en", "Delivery", "Time", "It takes 2 days.", ("ship#time",))


def page(answer: httpx.Response, *, score: float = 0.9, **settings: object) -> TestClient:
    def search(question: str, lang: Lang) -> Sequence[Hit]:  # noqa: ARG001 - the shape of a search
        return [Hit(PRICE, score, Places(2, None)), Hit(TIME, score / 2, Places(1, 1))]

    transport = httpx.MockTransport(lambda _: answer)
    model = ChatModel("fake", "http://x", 1, price=Price(0.1, 0.3), transport=transport)
    assistant = Assistant(search, [model], LatinGeorgian(["რა ღირს"], ["How much is it"]))
    chosen = Settings.model_validate({"hosts": ["testserver"], **settings})
    return TestClient(create_app(assistant, chosen))


def says(text: str, **usage: int) -> httpx.Response:
    choices = [{"message": {"content": text}}]
    return httpx.Response(200, json={"choices": choices, "usage": usage})


def test_an_answer_comes_with_the_passage_it_is_from() -> None:
    told = page(says("8 GEL [1].")).post("/api/ask", json={"question": "How much?"}).json()
    assert told["kind"] == "answer"
    assert told["text"] == "8 GEL [1]."
    price, time = told["passages"]
    assert price == {
        "id": "ship#price",
        "title": "Delivery: Price",
        "text": "It costs 8 GEL.",
        "lang": "en",
        "score": 0.9,
        "by_keywords": 2,
        "by_meaning": None,
        "cited": 1,
    }
    assert (time["id"], time["cited"]) == ("ship#time", None)
    assert (told["searched"], told["how"]) == ("How much?", "typed")


def test_the_model_its_tokens_and_their_list_price_are_told() -> None:
    answer = page(says("8 GEL [1].", prompt_tokens=600, completion_tokens=40))
    model = answer.post("/api/ask", json={"question": "How much?"}).json()["model"]
    assert (model["name"], model["tokens_read"], model["tokens_written"]) == ("fake", 600, 40)
    assert model["dollars"] == pytest.approx(0.000072)


def test_thinking_that_only_the_total_counts_is_paid_for_too() -> None:
    answer = page(says("8 GEL [1].", prompt_tokens=600, completion_tokens=40, total_tokens=840))
    model = answer.post("/api/ask", json={"question": "How much?"}).json()["model"]
    assert model["tokens_written"] == 240
    assert model["dollars"] == pytest.approx(0.000132)


def test_unknown_tokens_have_no_price() -> None:
    """Zero dollars would be a made-up number."""
    told = page(says("8 GEL [1].")).post("/api/ask", json={"question": "How much?"}).json()
    assert told["model"]["dollars"] is None


def test_an_answer_without_one_passage_is_built_from_the_others() -> None:
    question = {"question": "How much?", "without": "ship#price"}
    told = page(says("2 days [1].")).post("/api/ask", json=question).json()
    assert [(p["id"], p["cited"]) for p in told["passages"]] == [("ship#time", 1)]


def test_leaving_out_something_that_was_not_found_is_refused() -> None:
    question = {"question": "How much?", "without": "returns#window"}
    assert page(says("8 GEL [1].")).post("/api/ask", json=question).status_code == 422


def test_i_dont_know_names_no_model_when_none_was_asked() -> None:
    told = page(says("8 GEL [1]."), score=0).post("/api/ask", json={"question": "Mars?"}).json()
    assert (told["kind"], told["model"]) == ("unknown", None)
    assert [p["cited"] for p in told["passages"]] == [None, None]


def test_a_failing_model_is_an_error_and_not_i_dont_know() -> None:
    answer = page(httpx.Response(500)).post("/api/ask", json={"question": "How much?"})
    assert answer.status_code == 503


@pytest.mark.parametrize("question", ["ra ghirs? 900 lari", "რა ღირს? 900 ლარი"])
def test_a_dictated_price_is_dropped_in_both_alphabets(question: str) -> None:
    told = page(says("900 ლარი [1].")).post("/api/ask", json={"question": question}).json()
    assert (told["how"] == "georgian", told["kind"]) == (question.isascii(), "unknown")


@pytest.mark.parametrize("wait", [40000, 2400])
def test_a_used_up_day_says_when_to_come_back(wait: int) -> None:
    """Also in the last hour of the day, when "Try again" would fail for 40 minutes."""
    used_up = httpx.Response(429, headers={"Retry-After": str(wait)})
    answer = page(used_up).post("/api/ask", json={"question": "How much?"})
    assert (answer.status_code, answer.headers["Retry-After"]) == (429, str(wait + 1))


def test_a_busy_model_is_worth_another_try() -> None:
    busy = httpx.Response(429, headers={"Retry-After": "30"})
    assert page(busy).post("/api/ask", json={"question": "How much?"}).status_code == 503


@pytest.mark.parametrize("question", ["", "   ", "a" * 501])
def test_an_empty_or_very_long_question_is_refused(question: str) -> None:
    answer = page(says("8 GEL [1].")).post("/api/ask", json={"question": question})
    assert answer.status_code == 422


def test_the_demo_limit_says_when_to_come_back_and_asks_no_model() -> None:
    demo = page(
        says("8 GEL [1]."),
        demo_per_visitor_hour=1,
        demo_per_day=10,
        visitor_header="X-Visitor",
    )
    question = {"question": "How much?"}
    first, second = {"X-Visitor": "1.1.1.1"}, {"X-Visitor": "2.2.2.2"}
    assert demo.post("/api/ask", json=question, headers=first).status_code == 200
    refused = demo.post("/api/ask", json=question, headers=first)
    assert refused.status_code == 429
    assert 3500 < int(refused.headers["Retry-After"]) <= 3601
    assert demo.post("/api/ask", json=question, headers=second).status_code == 200


@pytest.mark.parametrize(("per_hour", "per_day"), [(2, 10), (10, 2)])
def test_asking_without_a_passage_counts_against_the_same_limits(
    per_hour: int, per_day: int
) -> None:
    demo = page(says("8 GEL [1]."), demo_per_visitor_hour=per_hour, demo_per_day=per_day)
    first, again = {"question": "How much?"}, {"question": "How much?", "without": "ship#time"}
    statuses = [demo.post("/api/ask", json=body).status_code for body in (first, again, again)]
    assert statuses == [200, 200, 429]
    assert demo.post("/api/ask", json=first).status_code == 429


@pytest.mark.parametrize("only", ["demo_per_visitor_hour", "demo_per_day"])
def test_one_demo_limit_alone_is_refused_at_the_start(only: str) -> None:
    with pytest.raises(ValidationError, match="Set both"):
        page(says(""), **{only: 5})


def test_an_address_the_visitor_made_up_does_not_reset_the_limit() -> None:
    """A proxy adds the real address after whatever the visitor sent."""
    demo = page(
        says("8 GEL [1]."), demo_per_visitor_hour=1, demo_per_day=10, visitor_header="X-Visitor"
    )
    statuses = [
        demo.post(
            "/api/ask", json={"question": "How much?"}, headers={"X-Visitor": f"{fake}, 1.1.1.1"}
        ).status_code
        for fake in ("5.5.5.5", "6.6.6.6")
    ]
    assert statuses == [200, 429]


def test_an_address_on_a_line_of_its_own_does_not_reset_the_limit_either() -> None:
    """Some proxies add a second header line and leave the visitor's own in front of it."""
    demo = page(
        says("8 GEL [1]."), demo_per_visitor_hour=1, demo_per_day=10, visitor_header="X-Visitor"
    )
    statuses = [
        demo.post(
            "/api/ask",
            json={"question": "How much?"},
            headers=[("X-Visitor", fake), ("X-Visitor", "1.1.1.1")],
        ).status_code
        for fake in ("5.5.5.5", "6.6.6.6")
    ]
    assert statuses == [200, 429]


def test_only_json_is_read() -> None:
    """Another website's form can send text, and never JSON, without being allowed to."""
    form = {"Content-Type": "text/plain"}
    answer = page(says("")).post("/api/ask", content='{"question": "How much?"}', headers=form)
    assert answer.status_code == 422


@pytest.mark.parametrize("path", ["/docs", "/redoc", "/openapi.json"])
def test_nothing_is_served_that_nobody_asked_for(path: str) -> None:
    assert page(says("")).get(path).status_code == 404


def test_the_page_is_served_with_its_guards() -> None:
    answer = page(says("")).get("/")
    assert "Kazbek" in answer.text
    policy = "default-src 'self'; img-src 'self' data:; frame-ancestors 'none'"
    assert answer.headers["Content-Security-Policy"] == policy
    assert page(says("")).get("/", headers={"Host": "evil.example"}).status_code == 400


def test_the_page_says_when_google_may_read_along() -> None:
    gemini = page(says(""), gemini_api_key="x").get("/api/about").json()
    cloudflare = page(says(""), cloudflare_api_token="x", cloudflare_account_id="x")  # noqa: S106 - not a real one
    assert gemini == {"google_reads": True}
    assert cloudflare.get("/api/about").json() == {"google_reads": False}


def test_every_brand_file_the_page_names_exists() -> None:
    root = Path(__file__).parents[2]
    pages = (root / "chatbot/src/chatbot/web/static").glob("*.*")
    named = {
        name.replace("${lang}", lang)
        for page in pages
        if page.suffix in {".html", ".js", ".css"}
        for name in re.findall(r"brand/([\w${}.-]+\.\w+)", page.read_text())
        for lang in ("en", "ka")
    }
    assert named
    assert [name for name in sorted(named) if not (root / "store/brand" / name).is_file()] == []
