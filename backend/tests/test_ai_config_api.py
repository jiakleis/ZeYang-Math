import json
import logging

import pytest

from app.ai.configuration import (
    AIAppConfig,
    AIConfigurationService,
    AppConfigStore,
    ApplicationMode,
)
from app.ai.configuration_api_service import AIConfigurationAPIService
from app.ai.credentials import CredentialStore
from app.api.v1.routes.ai_config import get_ai_config_api_service
from app.core.config import Settings
from app.main import app


class MemoryCredentialStore(CredentialStore):
    def __init__(self) -> None:
        self.value: str | None = None

    def save_key(self, key: str) -> None:
        self.value = key

    def get_key(self) -> str | None:
        return self.value

    def has_key(self) -> bool:
        return self.value is not None

    def delete_key(self) -> None:
        self.value = None


class MockResponse:
    status_code = 200

    def json(self):
        return {
            "id": "request-test",
            "model": "deepseek-chat",
            "choices": [{
                "message": {"content": '{"status":"ok"}'},
                "finish_reason": "stop",
            }],
            "usage": {"prompt_tokens": 4, "completion_tokens": 2},
        }


class MockHTTPClient:
    async def post_chat_completion(self, request):
        return MockResponse()


class FailingHTTPClient:
    async def post_chat_completion(self, request):
        raise RuntimeError(f"transport failed: {request.api_key}")


def make_service(
    mode: ApplicationMode,
    *,
    http_client=None,
) -> tuple[AIConfigurationAPIService, MemoryCredentialStore]:
    config = AIAppConfig(
        application_mode=mode,
        ai_enabled=mode is ApplicationMode.SELF_USE,
        network_enabled=mode is ApplicationMode.SELF_USE,
        provider="deepseek" if mode is ApplicationMode.SELF_USE else "fake",
        model="deepseek-chat" if mode is ApplicationMode.SELF_USE else "fake-question-model",
    )
    credentials = MemoryCredentialStore()
    settings = Settings(deepseek_base_url="https://api.deepseek.com")
    return (
        AIConfigurationAPIService(
            AIConfigurationService(AppConfigStore(config), settings),
            credentials,
            settings,
            http_client=http_client,
        ),
        credentials,
    )


@pytest.fixture
def override_config_service():
    installed = []

    def install(service):
        app.dependency_overrides[get_ai_config_api_service] = lambda: service
        installed.append(service)

    yield install
    app.dependency_overrides.pop(get_ai_config_api_service, None)


def test_default_student_mode_can_read_but_cannot_update_or_save(api_client, override_config_service) -> None:
    service, _ = make_service(ApplicationMode.STUDENT)
    override_config_service(service)

    status = api_client.get("/api/v1/ai/config")
    update = api_client.put("/api/v1/ai/config", json={"aiEnabled": True})
    credential = api_client.put(
        "/api/v1/ai/credentials/deepseek",
        json={"apiKey": "test-secret-key"},
    )
    connection = api_client.post("/api/v1/ai/config/test")

    assert status.status_code == 200
    assert status.json()["data"] == {
        "applicationMode": "student",
        "aiEnabled": False,
        "provider": "fake",
        "model": "fake-question-model",
        "networkEnabled": False,
        "hasCredential": False,
        "ready": False,
    }
    assert update.status_code == credential.status_code == connection.status_code == 403
    assert "test-secret-key" not in credential.text


def test_self_use_can_save_delete_and_report_configuration(api_client, override_config_service) -> None:
    service, credentials = make_service(ApplicationMode.SELF_USE)
    override_config_service(service)

    saved = api_client.put(
        "/api/v1/ai/credentials/deepseek",
        json={"apiKey": "test-secret-key"},
    )
    status = api_client.get("/api/v1/ai/config")
    updated = api_client.put(
        "/api/v1/ai/config",
        json={"model": "deepseek-reasoner", "networkEnabled": False},
    )

    assert saved.json()["data"] == {"hasCredential": True}
    assert credentials.get_key() == "test-secret-key"
    assert status.json()["data"]["ready"] is True
    assert status.json()["data"]["hasCredential"] is True
    assert updated.json()["data"]["model"] == "deepseek-reasoner"
    assert updated.json()["data"]["networkEnabled"] is False
    assert updated.json()["data"]["ready"] is False

    deleted = api_client.delete("/api/v1/ai/credentials/deepseek")
    assert deleted.json()["data"] == {"hasCredential": False}


@pytest.mark.parametrize("forbidden", ["apiKey", "baseUrl", "authorization"])
def test_config_rejects_forbidden_fields_without_echoing_values(
    api_client,
    override_config_service,
    forbidden,
) -> None:
    service, _ = make_service(ApplicationMode.SELF_USE)
    override_config_service(service)
    secret = "must-not-appear"

    response = api_client.put("/api/v1/ai/config", json={forbidden: secret})

    assert response.status_code == 400
    assert response.json()["error"]["message"] == "VALIDATION_ERROR"
    assert secret not in response.text


def test_connection_success_returns_only_safe_metadata(api_client, override_config_service) -> None:
    service, credentials = make_service(
        ApplicationMode.SELF_USE,
        http_client=MockHTTPClient(),
    )
    credentials.save_key("test-secret-key")
    override_config_service(service)

    response = api_client.post("/api/v1/ai/config/test")

    assert response.status_code == 200
    assert response.json()["data"]["provider"] == "deepseek"
    assert response.json()["data"]["model"] == "deepseek-chat"
    assert response.json()["data"]["latency"] >= 0
    serialized = json.dumps(response.json())
    assert "test-secret-key" not in serialized
    assert "authorization" not in serialized.lower()


def test_connection_failure_is_redacted_from_response_and_logs(
    api_client,
    override_config_service,
    caplog,
) -> None:
    service, credentials = make_service(
        ApplicationMode.SELF_USE,
        http_client=FailingHTTPClient(),
    )
    credentials.save_key("test-secret-key")
    override_config_service(service)

    with caplog.at_level(logging.INFO):
        response = api_client.post("/api/v1/ai/config/test")

    assert response.status_code == 503
    assert response.json()["error"]["message"] == "AI_PROVIDER_ERROR"
    assert "test-secret-key" not in response.text
    assert "test-secret-key" not in caplog.text


def test_credential_validation_error_never_reflects_request_body(
    api_client,
    override_config_service,
) -> None:
    service, _ = make_service(ApplicationMode.SELF_USE)
    override_config_service(service)

    response = api_client.put(
        "/api/v1/ai/credentials/deepseek",
        json={"apiKey": "", "authorization": "test-secret-key"},
    )

    assert response.status_code == 400
    assert "test-secret-key" not in response.text
    assert "authorization" not in response.text.lower()
