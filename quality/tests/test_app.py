"""The addresses, as a part or a browser calls them."""

import time
from collections.abc import Iterator, Mapping
from pathlib import Path

import httpx2
import pytest
from fastapi.testclient import TestClient
from pydantic import JsonValue

from quality.services.judge import Judge
from quality.services.measured import AttackRun, Measured, load_measured
from quality.services.settings import EXAMPLE_KEY
from quality.web.app import create_app
from tests.fakes import SAID, Providers, gateway, settings

KEY = {"Authorization": f"Bearer {EXAMPLE_KEY}"}
ASK: Mapping[str, JsonValue] = {
    "model": "chatbot",
    "metadata": {"conversation": "c1", "lang": "en"},
    "messages": [{"role": "user", "content": SAID}],
    "max_tokens": 50,
}


@pytest.fixture
def client(providers: Providers) -> Iterator[TestClient]:
    built = gateway(providers, limits={"chatbot": (2, 10**9)})
    app = create_app(settings(), built, Judge(built, built.traces, 1), built.traces, Measured())
    with TestClient(app, base_url="http://localhost") as client:
        yield client


def test_a_part_gets_an_answer_in_openais_shape(client: TestClient) -> None:
    said = client.post("/v1/chat/completions", json=ASK, headers=KEY).json()
    assert said["choices"][0]["message"]["content"] == "Yes. [1]"
    assert said["model"] == "Gemma 4 26B"
    assert said["usage"]["cost"] > 0


@pytest.mark.parametrize("address", ["/v1/chat/completions", "/v1/outcomes"])
@pytest.mark.parametrize("headers", [{}, {"Authorization": "Bearer guess"}])
def test_without_the_key_nothing_is_asked(
    client: TestClient, providers: Providers, address: str, headers: Mapping[str, str]
) -> None:
    assert client.post(address, json=ASK, headers=headers).status_code == 401
    assert providers.asked == []


def test_a_request_it_cannot_read_is_not_repeated_back(client: TestClient) -> None:
    said = client.post("/v1/chat/completions", json={**ASK, "max_tokens": SAID}, headers=KEY)
    assert said.status_code == 422
    assert "max_tokens" in said.text
    assert SAID not in said.text


def test_over_the_limit_it_says_when_to_come_back(client: TestClient) -> None:
    for n in range(2):
        body = {**ASK, "messages": [{"role": "user", "content": f"boots or tents, {n}?"}]}
        client.post("/v1/chat/completions", json=body, headers=KEY)
    said = client.post("/v1/chat/completions", json={**ASK, "max_tokens": 51}, headers=KEY)
    assert said.status_code == 429
    assert 0 < int(said.headers["Retry-After"]) <= 86_401


def test_when_every_model_is_down_it_says_so(client: TestClient, providers: Providers) -> None:
    providers.down = True
    assert client.post("/v1/chat/completions", json=ASK, headers=KEY).status_code == 503


@pytest.mark.parametrize("days", [1, 7, 30])
def test_the_page_never_gets_what_was_said(client: TestClient, days: int) -> None:
    client.post("/v1/chat/completions", json=ASK, headers=KEY)
    traffic = client.get("/api/traffic", params={"days": days})
    seen = traffic.json()
    assert (seen["conversation_count"], seen["routes"][0]["requests"]) == (1, 1)
    assert abs(seen["now"] - seen["since"] - days * 86_400) < 1
    assert abs(seen["now"] - time.time()) < 60
    assert SAID not in traffic.text
    assert "Yes." not in traffic.text


def test_a_strange_period_is_refused(client: TestClient) -> None:
    assert client.get("/api/traffic", params={"days": 3650}).status_code == 422


def test_the_page_can_only_load_its_own_files(client: TestClient) -> None:
    page = client.get("/")
    assert page.status_code == 200
    assert page.headers["Content-Security-Policy"].startswith("default-src 'self'")


def test_another_sites_name_is_refused(client: TestClient) -> None:
    assert client.get("/", headers={"Host": "evil.example"}).status_code == 400


def test_the_parts_reach_it_on_this_computer_whatever_the_page_is_called(
    providers: Providers,
) -> None:
    built = gateway(providers)
    judge = Judge(built, built.traces, 1)
    app = create_app(
        settings(hosts=["demo.example"], gateway_key=EXAMPLE_KEY + "-no-more"),
        built,
        judge,
        built.traces,
        Measured(),
    )
    with TestClient(app, base_url="http://127.0.0.1:8330") as client:
        own = {"Authorization": f"Bearer {EXAMPLE_KEY}-no-more"}
        assert client.get("/v1/about", headers=own).status_code == 200


def test_a_run_without_rows_is_not_measured(tmp_path: Path) -> None:
    """The page draws from the first row, and would stop at an empty list."""
    empty = AttackRun(date="2026-12-21", rows=[])
    (tmp_path / "attacks.json").write_text(empty.model_dump_json(), "utf-8")
    assert load_measured(tmp_path).attacks is None


def test_a_part_can_ask_who_reads_the_text(client: TestClient) -> None:
    assert client.get("/v1/about", headers=KEY).json() == {"google_reads": True}


def test_every_word_exists_in_both_languages(client: TestClient) -> None:
    """The page has no build step, so nothing else would notice a missing translation."""
    page = httpx2.Response(200, text=client.get("/words.js").text).text
    english, georgian = page.split("\n  ka: {\n")
    names = [
        [
            line.split(":")[0].strip()
            for line in half.splitlines()
            if line.startswith("    ") and line[4].isalpha() and ":" in line
        ]
        for half in (english.split("\n  en: {\n")[1], georgian)
    ]
    assert names[0] == names[1]
