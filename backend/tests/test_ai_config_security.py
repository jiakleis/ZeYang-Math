import logging

from app.core.config import Settings, get_settings


def test_deepseek_key_is_hidden_from_settings_repr() -> None:
    settings = Settings(deepseek_api_key="test-secret")
    assert settings.deepseek_api_key == "test-secret"
    assert "test-secret" not in repr(settings)


def test_environment_key_does_not_change_safe_defaults(monkeypatch) -> None:
    monkeypatch.setenv("DEEPSEEK_API_KEY", "test-secret")
    monkeypatch.delenv("AI_ENABLED", raising=False)
    monkeypatch.delenv("AI_PROVIDER", raising=False)
    get_settings.cache_clear()
    settings = get_settings()
    assert settings.ai_enabled is False
    assert settings.ai_provider == "fake"
    assert "test-secret" not in repr(settings)
    get_settings.cache_clear()


def test_key_is_not_written_to_logs(caplog) -> None:
    settings = Settings(deepseek_api_key="test-secret")
    with caplog.at_level(logging.INFO):
        logging.getLogger("ai-config-test").info("settings=%r", settings)
    assert "test-secret" not in caplog.text


def test_key_is_not_returned_by_ai_status_api(api_client, monkeypatch) -> None:
    monkeypatch.setenv("DEEPSEEK_API_KEY", "test-secret")
    monkeypatch.setenv("AI_PROVIDER", "fake")
    get_settings.cache_clear()
    try:
        response = api_client.get("/api/v1/ai/status")
    finally:
        get_settings.cache_clear()
    assert response.status_code == 200
    assert "test-secret" not in response.text
    assert "apiKey" not in response.text
    assert "deepseekApiKey" not in response.text
