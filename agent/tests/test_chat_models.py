import httpx2
import pytest

from agent.services.chat_models import ChatModel, ModelError
from agent.services.settings import Settings

pytestmark = pytest.mark.anyio


@pytest.mark.parametrize(
    ("body", "headers", "wait"),
    [
        ("Requests per minute exceeded", {}, 15),
        ("Requests per minute exceeded", {"retry-after": "7"}, 7),
        ("Generate content requests per day limit exceeded", {"retry-after": "7"}, 86_400),
        ("you have used up your daily free allocation", {}, 86_400),
    ],
)
async def test_a_full_model_says_how_long_to_wait(
    body: str, headers: dict[str, str], wait: float
) -> None:
    full = httpx2.MockTransport(lambda _: httpx2.Response(429, text=body, headers=headers))
    model = ChatModel("m", "http://model.test", timeout=5, turn_seconds=60, transport=full)
    with pytest.raises(ModelError) as raised:
        await model.reply([], [])
    assert raised.value.retry_after == wait


def test_a_cloudflare_model_can_be_measured_with_its_own_key_and_address() -> None:
    keys = {"cloudflare_api_token": "c", "cloudflare_account_id": "id", "gemini_api_key": "g"}
    settings = Settings.model_validate(keys)
    gemma = settings.hosted("@cf/google/gemma-4-26b-a4b-it")
    assert (gemma.key, gemma.base_url.split("/")[-3]) == ("c", "id")
    assert gemma.headers == {}  # Cloudflare refuses the name of a gateway the account doesn't have
    ours = Settings.model_validate(keys | {"cloudflare_gateway": "ours"})
    assert ours.hosted("@cf/x").headers == {"cf-aig-gateway-id": "ours"}
    assert settings.hosted().key == "g"
    assert [model.name for model in settings.models()] == [
        "gemini-3.5-flash-lite",
        "gemini-3.1-flash-lite",
    ]


def test_cloudflares_key_alone_is_enough_and_half_of_it_is_no_key() -> None:
    """The project's README sends people to Cloudflare for a key, and the agent didn't take it."""
    keys = {"cloudflare_api_token": "c", "cloudflare_account_id": "id"}
    [model] = Settings.model_validate(keys).models()
    assert (model.name, model.key) == ("@cf/google/gemma-4-26b-a4b-it", "c")
    [chosen] = Settings.model_validate(keys | {"hosted_model": "@cf/x"}).models()
    assert chosen.name == "@cf/x"
    assert Settings.model_validate({"cloudflare_api_token": "c"}).models() == []
    assert Settings.model_validate({}).models() == []
