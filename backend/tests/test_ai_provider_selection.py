import pytest

from app.ai.errors import AIConfigurationError
from app.ai.providers import DeepSeekProvider, FakeProvider, get_ai_provider
from app.core.config import Settings


class NoNetworkClient:
    async def post_chat_completion(self, *_args, **_kwargs):
        raise AssertionError("network must not be used in provider selection tests")


def test_fake_configuration_selects_fake_provider() -> None:
    assert isinstance(get_ai_provider(Settings(ai_provider="fake")), FakeProvider)


def test_deepseek_with_key_and_transport_selects_deepseek_provider() -> None:
    provider = get_ai_provider(
        Settings(
            ai_provider="deepseek",
            ai_model="deepseek-chat",
            ai_max_output_tokens=512,
            deepseek_api_key="test-key",
        ),
        http_client=NoNetworkClient(),
    )
    assert isinstance(provider, DeepSeekProvider)
    assert provider.model == "deepseek-chat"
    assert provider.max_tokens == 512
    assert "test-key" not in repr(provider)


def test_deepseek_without_key_never_falls_back_to_fake() -> None:
    with pytest.raises(AIConfigurationError) as error:
        get_ai_provider(Settings(ai_provider="deepseek"), http_client=NoNetworkClient())
    assert error.value.code == "AI_CONFIGURATION_ERROR"


def test_unknown_provider_is_configuration_error() -> None:
    with pytest.raises(AIConfigurationError):
        get_ai_provider(Settings(ai_provider="unknown"), http_client=NoNetworkClient())
