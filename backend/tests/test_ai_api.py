from app.ai.providers import FakeProvider
from app.ai.service import AIService
from app.api.v1.routes.ai import get_ai_service
from app.core.config import Settings


def test_ai_status_is_safe_and_disabled_by_default(api_client) -> None:
    response = api_client.get("/api/v1/ai/status")
    assert response.status_code == 200
    assert response.json()["data"] == {
        "enabled": False,
        "provider": "fake",
        "model": "fake-question-model",
        "configured": True,
    }
    assert "key" not in response.text.lower()


def test_ai_health_returns_disabled_as_normal_state(api_client) -> None:
    response = api_client.get("/api/v1/ai/health")
    assert response.status_code == 200
    assert response.json()["data"]["reason"] == "disabled"
    assert response.json()["data"]["healthy"] is False


def test_ai_health_uses_injected_fake_provider(api_client, db_session) -> None:
    provider = FakeProvider()
    api_client.app.dependency_overrides[get_ai_service] = lambda: AIService(
        db_session, Settings(ai_enabled=True), provider,
    )
    try:
        response = api_client.get("/api/v1/ai/health")
    finally:
        api_client.app.dependency_overrides.pop(get_ai_service, None)
    assert response.status_code == 200
    assert response.json()["data"]["healthy"] is True
    assert response.json()["data"]["traceId"]
    assert provider.call_count == 1
    assert "key" not in response.text.lower()
