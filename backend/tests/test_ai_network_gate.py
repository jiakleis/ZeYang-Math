import pytest

from app.ai.errors import AIConfigurationError, AINetworkDisabledError
from app.ai.providers import DeepSeekHttpClient, DeepSeekProvider, get_ai_provider
from app.core.config import Settings, get_settings
from app.api.v1.routes.ai_config import get_ai_config_api_service


def deepseek_settings(**overrides) -> Settings:
    values = {
        "ai_provider": "deepseek",
        "ai_model": "deepseek-chat",
        "deepseek_api_key": "test-key",
        "deepseek_base_url": "https://api.deepseek.example",
    }
    values.update(overrides)
    return Settings(**values)


def test_factory_network_gate_blocks_real_client_by_default() -> None:
    with pytest.raises(AINetworkDisabledError) as error:
        get_ai_provider(deepseek_settings())
    assert error.value.code == "AI_NETWORK_DISABLED"
    assert "test-key" not in str(error.value)


def test_real_ai_test_gate_is_also_required() -> None:
    with pytest.raises(AINetworkDisabledError):
        get_ai_provider(deepseek_settings(ai_network_enabled=True, real_ai_test=False))


def test_both_explicit_gates_create_real_transport_without_sending() -> None:
    provider = get_ai_provider(deepseek_settings(ai_network_enabled=True, real_ai_test=True))
    assert isinstance(provider, DeepSeekProvider)
    assert isinstance(provider._http_client, DeepSeekHttpClient)


def test_missing_base_url_fails_before_real_client_creation() -> None:
    with pytest.raises(AIConfigurationError):
        get_ai_provider(deepseek_settings(
            ai_network_enabled=True,
            real_ai_test=True,
            deepseek_base_url="",
        ))


def test_network_configuration_defaults_are_off(monkeypatch) -> None:
    for name in ("AI_NETWORK_ENABLED", "REAL_AI_TEST", "DEEPSEEK_BASE_URL"):
        monkeypatch.delenv(name, raising=False)
    get_settings.cache_clear()
    settings = get_settings()
    assert settings.ai_network_enabled is False
    assert settings.real_ai_test is False
    assert settings.deepseek_base_url == ""
    get_settings.cache_clear()


def test_generation_api_is_blocked_before_provider_when_network_is_off(api_client, monkeypatch) -> None:
    monkeypatch.setenv("APPLICATION_MODE", "self_use")
    monkeypatch.setenv("AI_ENABLED", "true")
    monkeypatch.setenv("AI_PROVIDER", "deepseek")
    monkeypatch.setenv("DEEPSEEK_API_KEY", "test-key")
    monkeypatch.setenv("DEEPSEEK_BASE_URL", "https://api.deepseek.example")
    monkeypatch.setenv("AI_NETWORK_ENABLED", "false")
    monkeypatch.setenv("REAL_AI_TEST", "false")
    get_settings.cache_clear()
    get_ai_config_api_service.cache_clear()
    try:
        response = api_client.post("/api/v1/ai/generation/candidates", json={
            "knowledgePointId": "not-reached",
            "knowledgePointName": "不应发送",
            "difficulty": "medium",
            "questionTypes": ["choice"],
            "count": 1,
            "promptVersion": "question-generation.v1",
        })
    finally:
        get_settings.cache_clear()
        get_ai_config_api_service.cache_clear()
    assert response.status_code == 503
    assert response.json()["error"]["message"] == "AI_NETWORK_DISABLED"
    assert "test-key" not in response.text
    assert "Authorization" not in response.text
