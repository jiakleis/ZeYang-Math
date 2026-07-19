import pytest

from app.core.config import get_settings


def test_ai_defaults_are_safe(monkeypatch) -> None:
    for name in ("AI_ENABLED", "AI_PROVIDER", "AI_MODEL", "AI_TIMEOUT_SECONDS", "AI_MAX_RETRIES", "AI_MAX_OUTPUT_TOKENS", "AI_LOG_PAYLOADS", "DEEPSEEK_API_KEY", "DEEPSEEK_BASE_URL", "AI_NETWORK_ENABLED", "REAL_AI_TEST"):
        monkeypatch.delenv(name, raising=False)
    get_settings.cache_clear()
    settings = get_settings()
    assert settings.ai_enabled is False
    assert settings.ai_provider == "fake"
    assert settings.ai_model == "fake-question-model"
    assert settings.ai_timeout_seconds == 30
    assert settings.ai_max_retries == 2
    assert settings.ai_max_output_tokens == 4096
    assert settings.deepseek_api_key == ""
    assert settings.deepseek_base_url == ""
    assert settings.ai_network_enabled is False
    assert settings.real_ai_test is False
    assert settings.ai_log_payloads is False
    get_settings.cache_clear()


@pytest.mark.parametrize(("name", "value"), [("AI_TIMEOUT_SECONDS", "0"), ("AI_MAX_RETRIES", "-1"), ("AI_MAX_OUTPUT_TOKENS", "0")])
def test_invalid_ai_numeric_config_is_rejected(monkeypatch, name: str, value: str) -> None:
    monkeypatch.setenv(name, value)
    get_settings.cache_clear()
    with pytest.raises(ValueError):
        get_settings()
    get_settings.cache_clear()
