"""Which model answers, given the keys someone has."""

import pytest
from pydantic import ValidationError

from chatbot.services.settings import Settings

GEMINI = {"gemini_api_key": "g"}
CLOUDFLARE = {"cloudflare_api_token": "c", "cloudflare_account_id": "id"}


@pytest.mark.parametrize(
    ("keys", "hosted"),
    [
        (GEMINI, ["gemini-3.5-flash-lite"]),
        (CLOUDFLARE, ["@cf/google/gemma-4-26b-a4b-it"]),
        (GEMINI | CLOUDFLARE, ["gemini-3.5-flash-lite", "@cf/google/gemma-4-26b-a4b-it"]),
        ({}, []),
        (GEMINI | {"hosted_model": "gemini-x"}, ["gemini-x"]),
    ],
)
def test_only_hosted_models_with_a_key_answer_and_the_other_host_is_the_fallback(
    keys: dict[str, str], hosted: list[str]
) -> None:
    names = [model.name for model in Settings.model_validate(keys).answering()]
    assert names == hosted


def test_cloudflares_models_go_through_the_spending_stop_and_geminis_do_not() -> None:
    ours = Settings.model_validate(CLOUDFLARE | {"cloudflare_gateway": "ours"})
    assert ours.answering()[0].headers == {"cf-aig-gateway-id": "ours"}
    assert ours.cloudflare_headers["cf-aig-gateway-id"] == "ours"
    assert Settings.model_validate(GEMINI).answering()[0].headers == {}


def test_an_account_without_a_gateway_is_not_asked_for_one() -> None:
    """Cloudflare refuses the call when the account has no gateway of that name."""
    settings = Settings.model_validate(CLOUDFLARE)
    assert settings.answering()[0].headers == {}
    assert settings.cloudflare_headers == {"Authorization": "Bearer c"}


@pytest.mark.parametrize("only", CLOUDFLARE)
def test_half_of_cloudflares_settings_is_refused_at_the_start(only: str) -> None:
    with pytest.raises(ValidationError, match="Set both"):
        Settings.model_validate({only: CLOUDFLARE[only]})


@pytest.mark.parametrize(
    ("keys", "model"),
    [(GEMINI, "@cf/google/gemma-4-26b-a4b-it"), (CLOUDFLARE, "gemini-x"), ({}, "gemini-x")],
)
def test_a_hosted_model_without_its_key_is_refused_at_the_start(
    keys: dict[str, str], model: str
) -> None:
    with pytest.raises(ValidationError, match="HOSTED_MODEL"):
        Settings.model_validate(keys | {"hosted_model": model})


def test_a_setup_mistake_never_prints_a_key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CLOUDFLARE_API_TOKEN", "abcdefghijklmnopqrstuvwxyz")
    with pytest.raises(ValidationError) as error:
        Settings()
    assert "xyz" not in str(error.value)


@pytest.mark.parametrize("limits", [(-1, 5), (5, -1)])
def test_a_limit_below_zero_is_refused(limits: tuple[int, int]) -> None:
    hourly, daily = limits
    with pytest.raises(ValidationError):
        Settings.model_validate({"demo_per_visitor_hour": hourly, "demo_per_day": daily})


def test_a_model_is_priced_only_when_we_know_its_price() -> None:
    for keys in (GEMINI, CLOUDFLARE, {}):
        assert all(model.price for model in Settings.model_validate(keys).answering())
    assert Settings.model_validate(GEMINI).hosted("gemini-x").price is None


def test_each_open_model_is_told_not_to_think_aloud_in_its_own_words() -> None:
    settings = Settings.model_validate(CLOUDFLARE)
    assert "chat_template_kwargs" in settings.hosted("@cf/google/gemma-4-26b-a4b-it").options
    assert settings.hosted("@cf/deepseek-ai/deepseek-v4.1-flash-1214").options == {
        "reasoning_effort": "none"
    }
    assert settings.hosted("@cf/openai/gpt-oss-120b").options == {"reasoning_effort": "low"}
    off = {"chat_template_kwargs": {"enable_thinking": False}}
    assert settings.hosted("@cf/qwen/qwen3.8-27b").options == off
    glm = settings.hosted("@cf/zai-org/glm-5.3")
    assert (glm.options, glm.thinks, glm.timeout) == ({}, 4000, 90)
    assert settings.hosted("@cf/qwen/qwen3.8-27b").thinks == 0
