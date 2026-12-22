import json
import logging

import httpx
import pytest

from chatbot.services.chat_models import ChatModel, ModelError, first_reply


def model(name: str, status: int, body: object, **headers: str) -> ChatModel:
    def respond(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/v1/chat/completions"
        assert json.loads(request.content)["model"] == name
        return httpx.Response(status, json=body, headers=headers)

    return ChatModel(name, "http://x/v1", 1, transport=httpx.MockTransport(respond))


def says(text: str | None, finish: str = "stop") -> object:
    return {"choices": [{"message": {"content": text}, "finish_reason": finish}]}


def test_the_first_model_that_answers_wins() -> None:
    models = [model("hosted", 429, {}), model("local", 200, says("8 GEL [1]"))]
    reply, failed = first_reply(models, "rules", "question")
    assert (reply.model, reply.text, failed) == ("local", "8 GEL [1]", ["hosted: HTTP 429"])


def test_when_all_fail_the_reasons_are_kept() -> None:
    models = [model("hosted", 503, {}), model("local", 200, says(None))]
    with pytest.raises(ModelError, match=r"hosted: HTTP 503; local: a reply without text"):
        first_reply(models, "rules", "question")


def test_no_model_is_an_error_too() -> None:
    with pytest.raises(ModelError, match="no model is set up"):
        first_reply([], "rules", "question")


def test_half_an_answer_is_not_an_answer() -> None:
    with pytest.raises(ModelError, match="length"):
        model("m", 200, says("It costs", "length")).reply("rules", "question")


def test_waiting_is_offered_only_when_it_helps() -> None:
    with pytest.raises(ModelError) as busy:
        model("m", 429, {}, **{"retry-after": "7"}).reply("rules", "question")
    with pytest.raises(ModelError) as refused:
        model("m", 400, {}).reply("rules", "question")
    assert (busy.value.retry_after, refused.value.retry_after) == (7, None)


def test_the_key_and_the_models_own_options_are_sent() -> None:
    sent: list[httpx.Request] = []

    def respond(request: httpx.Request) -> httpx.Response:
        sent.append(request)
        return httpx.Response(200, json=says("8 GEL [1]"))

    options = {"chat_template_kwargs": {"enable_thinking": False}}
    transport = httpx.MockTransport(respond)
    gateway = {"cf-aig-gateway-id": "g"}
    ChatModel(
        "m", "http://x", 1, key="k", options=options, transport=transport, headers=gateway
    ).reply("", "")
    assert sent[0].headers["Authorization"] == "Bearer k"
    assert sent[0].headers["cf-aig-gateway-id"] == "g"
    assert json.loads(sent[0].content)["chat_template_kwargs"] == {"enable_thinking": False}


def test_the_key_never_shows_in_logs() -> None:
    assert "secret" not in repr(ChatModel("m", "http://x", 1, key="secret"))


def test_a_models_address_is_never_logged(caplog: pytest.LogCaptureFixture) -> None:
    """Cloudflare's holds the account id."""
    model = ChatModel(
        "m",
        "http://x/accounts/abc",
        1,
        transport=httpx.MockTransport(lambda _: httpx.Response(500)),
    )
    with caplog.at_level(logging.INFO), pytest.raises(ModelError):
        model.reply("", "")
    assert "abc" not in caplog.text


def test_a_timeout_the_host_reports_is_worth_waiting_for() -> None:
    with pytest.raises(ModelError) as slow:
        model("m", 408, {}).reply("rules", "question")
    assert slow.value.retry_after is not None


@pytest.mark.parametrize("body", [says(""), says("  \n"), says("8 GEL", "content_filter")])
def test_an_empty_or_stopped_reply_is_a_failure(body: object) -> None:
    with pytest.raises(ModelError):
        model("m", 200, body).reply("rules", "question")
