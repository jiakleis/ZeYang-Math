import logging

import pytest

from app.ai.configuration import AIAppConfig, AIConfigurationService, AppConfigStore, ApplicationMode
from app.ai.configuration_api_service import AIConfigurationAPIService
from app.ai.credentials import CredentialStore
from app.ai.errors import AIConfigurationError, AICredentialNotConfiguredError
from app.ai.providers import DeepSeekProvider
from app.core.config import Settings


class MemoryCredentialStore(CredentialStore):
    def __init__(self, value: str | None = None) -> None:
        self.value = value

    def save_key(self, key: str) -> None: self.value = key
    def get_key(self) -> str | None: return self.value
    def has_key(self) -> bool: return self.value is not None
    def delete_key(self) -> None: self.value = None


class NoNetworkClient:
    async def post_chat_completion(self, request):
        raise AssertionError("provider construction must not call the network")


def service(mode: ApplicationMode, key: str | None, *, environment_key: str = "") -> AIConfigurationAPIService:
    config = AIAppConfig(
        application_mode=mode,
        ai_enabled=True,
        network_enabled=True,
        provider="deepseek",
        model="deepseek-chat",
    )
    settings = Settings(
        deepseek_api_key=environment_key,
        deepseek_base_url="https://api.deepseek.com",
    )
    return AIConfigurationAPIService(
        AIConfigurationService(AppConfigStore(config), settings),
        MemoryCredentialStore(key),
        settings,
    )


def test_student_mode_with_credential_cannot_create_deepseek_provider() -> None:
    subject = service(ApplicationMode.STUDENT, "credential-secret")

    with pytest.raises(AIConfigurationError) as error:
        subject.create_provider(http_client=NoNetworkClient())

    assert error.value.code == "AI_CONFIGURATION_ERROR"
    assert "credential-secret" not in str(error.value)


def test_self_use_with_credential_creates_deepseek_provider() -> None:
    subject = service(ApplicationMode.SELF_USE, "credential-secret")

    provider = subject.create_provider(http_client=NoNetworkClient())

    assert isinstance(provider, DeepSeekProvider)
    assert provider.model == "deepseek-chat"
    assert "credential-secret" not in repr(provider)


def test_self_use_without_any_credential_has_specific_error() -> None:
    subject = service(ApplicationMode.SELF_USE, None)

    with pytest.raises(AICredentialNotConfiguredError) as error:
        subject.create_provider(http_client=NoNetworkClient())

    assert error.value.code == "AI_CREDENTIAL_NOT_CONFIGURED"


def test_environment_key_remains_compatible() -> None:
    subject = service(ApplicationMode.SELF_USE, None, environment_key="environment-secret")

    provider = subject.create_provider(http_client=NoNetworkClient())

    assert isinstance(provider, DeepSeekProvider)
    assert "environment-secret" not in repr(provider)


def test_credential_manager_key_has_priority_and_never_enters_logs(caplog) -> None:
    subject = service(
        ApplicationMode.SELF_USE,
        "credential-secret",
        environment_key="environment-secret",
    )

    with caplog.at_level(logging.INFO):
        provider = subject.create_provider(http_client=NoNetworkClient())
        logging.getLogger("provider-credentials").info("provider=%r", provider)

    assert provider._api_key == "credential-secret"
    assert "credential-secret" not in caplog.text
    assert "environment-secret" not in caplog.text
