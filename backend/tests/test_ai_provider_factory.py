import pytest

from app.ai.errors import AIConfigurationError
from app.ai.providers import FakeProvider, get_ai_provider
from app.core.config import Settings


def test_factory_returns_fake_provider_by_default() -> None:
    provider = get_ai_provider(Settings())
    assert isinstance(provider, FakeProvider)
    assert provider.model == "fake-question-model"


def test_factory_preserves_explicit_fake_mode() -> None:
    provider = get_ai_provider(Settings(), fake_mode="validQuestions")
    assert isinstance(provider, FakeProvider)
    assert provider.mode == "validQuestions"


def test_deepseek_without_injected_client_is_blocked_by_network_gate() -> None:
    with pytest.raises(AIConfigurationError) as error:
        get_ai_provider(Settings(ai_provider="deepseek", deepseek_api_key="test-secret"))
    assert error.value.code == "AI_NETWORK_DISABLED"
    assert "test-secret" not in str(error.value)


def test_unknown_provider_fails_with_configuration_error() -> None:
    with pytest.raises(AIConfigurationError) as error:
        get_ai_provider(Settings(ai_provider="unknown"))
    assert error.value.code == "AI_CONFIGURATION_ERROR"
