import logging

import pytest

from app.ai.configuration import (
    AIAppConfig,
    AIConfigurationService,
    AppConfigStore,
    ApplicationMode,
)
from app.ai.errors import AIConfigurationError
from app.ai.providers import DeepSeekProvider, FakeProvider
from app.core.config import Settings


class NoNetworkClient:
    async def post_chat_completion(self, request):  # pragma: no cover - construction only
        raise AssertionError("network must not be called")


def test_default_configuration_is_safe_student_mode() -> None:
    effective = AIConfigurationService(AppConfigStore(), Settings()).get_effective_settings()

    assert effective.application_mode is ApplicationMode.STUDENT
    assert effective.ai_enabled is False
    assert effective.network_enabled is False
    assert effective.provider == "fake"
    assert effective.model == "fake-question-model"
    assert effective.real_provider_allowed is False


def test_disabled_student_mode_cannot_create_real_provider() -> None:
    service = AIConfigurationService(
        AppConfigStore(AIAppConfig(provider="deepseek")),
        Settings(deepseek_api_key="test-secret", real_ai_test=True),
    )

    with pytest.raises(AIConfigurationError) as error:
        service.create_provider(http_client=NoNetworkClient())

    assert error.value.code == "AI_CONFIGURATION_ERROR"
    assert "test-secret" not in str(error.value)


def test_self_use_configuration_can_create_injected_real_provider() -> None:
    store = AppConfigStore(AIAppConfig(
        application_mode=ApplicationMode.SELF_USE,
        ai_enabled=True,
        network_enabled=True,
        provider="deepseek",
        model="deepseek-chat",
    ))
    service = AIConfigurationService(
        store,
        Settings(
            deepseek_api_key="test-secret",
            deepseek_base_url="https://api.deepseek.com",
            real_ai_test=True,
        ),
    )

    effective = service.get_effective_settings()
    provider = service.create_provider(http_client=NoNetworkClient())

    assert effective.application_mode is ApplicationMode.SELF_USE
    assert effective.real_provider_allowed is True
    assert isinstance(provider, DeepSeekProvider)
    assert provider.model == "deepseek-chat"


def test_default_configuration_still_creates_fake_provider() -> None:
    provider = AIConfigurationService(AppConfigStore(), Settings()).create_provider()
    assert isinstance(provider, FakeProvider)


def test_non_sensitive_configuration_logging_cannot_include_credentials(caplog) -> None:
    config = AIAppConfig(
        application_mode=ApplicationMode.SELF_USE,
        ai_enabled=True,
        network_enabled=True,
        provider="deepseek",
        model="deepseek-chat",
    )
    service = AIConfigurationService(
        AppConfigStore(config),
        Settings(deepseek_api_key="test-secret"),
    )

    with caplog.at_level(logging.INFO):
        logging.getLogger("ai-configuration").info(
            "config=%r effective=%r",
            config,
            service.get_effective_settings(),
        )

    assert "test-secret" not in caplog.text
    assert "api_key" not in caplog.text.lower()
    assert "authorization" not in caplog.text.lower()
