import json
from typing import Any

from sqlalchemy import func, select

from app.api.v1.routes.ai_generation import get_deepseek_http_client
from app.api.v1.routes.ai_config import get_ai_config_api_service
from app.core.config import get_settings
from app.models import AICandidateQuestion, AILog, KnowledgePoint, Question


class MockResponse:
    def __init__(self, status_code: int, payload: dict[str, Any]) -> None:
        self.status_code = status_code
        self.payload = payload

    def json(self) -> dict[str, Any]:
        return self.payload


class MockDeepSeekClient:
    def __init__(self, outcomes: list[MockResponse | Exception]) -> None:
        self.outcomes = outcomes
        self.calls: list[dict[str, Any]] = []

    async def post_chat_completion(self, request: Any) -> MockResponse:
        self.calls.append(request)
        outcome = self.outcomes.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return outcome


def deepseek_success_response() -> MockResponse:
    candidate = {
        "questionType": "choice",
        "difficulty": "medium",
        "stem": "方程 x + 1 = 3 的解是？",
        "options": [
            {"key": "A", "content": "x=0"},
            {"key": "B", "content": "x=1"},
            {"key": "C", "content": "x=2"},
            {"key": "D", "content": "x=3"},
        ],
        "standardAnswer": "C",
        "explanation": "移项后可得 x=2。",
        "keySteps": [],
        "commonMistakes": [],
        "totalScore": 4,
    }
    return MockResponse(200, {
        "id": "deepseek-request-001",
        "model": "deepseek-chat",
        "choices": [{
            "message": {"content": json.dumps({
                "schemaVersion": "question-generation.v1",
                "questions": [candidate],
            }, ensure_ascii=False)},
            "finish_reason": "stop",
        }],
        "usage": {"prompt_tokens": 100, "completion_tokens": 50},
    })


def seed_point(db_session) -> None:
    db_session.add(KnowledgePoint(
        id="kp-deepseek-mock",
        code="KP-DEEPSEEK-MOCK",
        name="一元一次方程",
        grades=["初一"],
        exam_category="代数",
        category="方程",
        supported_question_types=["choice"],
        status="active",
    ))
    db_session.commit()


def request_payload() -> dict[str, Any]:
    return {
        "knowledgePointId": "kp-deepseek-mock",
        "knowledgePointName": "一元一次方程",
        "difficulty": "medium",
        "questionTypes": ["choice"],
        "count": 1,
        "promptVersion": "question-generation.v1",
    }


def configure_deepseek(monkeypatch) -> None:
    monkeypatch.setenv("APPLICATION_MODE", "self_use")
    monkeypatch.setenv("AI_ENABLED", "true")
    monkeypatch.setenv("AI_NETWORK_ENABLED", "true")
    monkeypatch.setenv("AI_PROVIDER", "deepseek")
    monkeypatch.setenv("AI_MODEL", "deepseek-chat")
    monkeypatch.setenv("DEEPSEEK_API_KEY", "test-key")
    monkeypatch.setenv("AI_MAX_RETRIES", "2")
    get_settings.cache_clear()
    get_ai_config_api_service.cache_clear()


def test_mock_deepseek_full_api_chain_persists_candidate_and_usage(
    api_client, db_session, monkeypatch
) -> None:
    seed_point(db_session)
    configure_deepseek(monkeypatch)
    client = MockDeepSeekClient([deepseek_success_response()])
    api_client.app.dependency_overrides[get_deepseek_http_client] = lambda: client
    try:
        response = api_client.post("/api/v1/ai/generation/candidates", json=request_payload())
    finally:
        api_client.app.dependency_overrides.pop(get_deepseek_http_client, None)
        get_settings.cache_clear()
        get_ai_config_api_service.cache_clear()

    assert response.status_code == 200
    data = response.json()["data"]
    assert data["status"] == "succeeded"
    assert data["validCount"] == 1
    assert db_session.scalar(select(func.count()).select_from(AICandidateQuestion)) == 1
    assert db_session.scalar(select(func.count()).select_from(Question)) == 0
    log = db_session.scalar(select(AILog))
    assert log is not None
    assert (log.provider, log.model) == ("deepseek", "deepseek-chat")
    assert (log.input_tokens, log.output_tokens, log.total_tokens) == (100, 50, 150)
    assert log.provider_request_id == "deepseek-request-001"
    serialized = response.text + " " + " ".join(str(value) for value in vars(log).values())
    for forbidden in ("test-key", "Authorization", "system rules", "student"):
        assert forbidden not in serialized


def test_mock_timeout_retries_then_succeeds(api_client, db_session, monkeypatch) -> None:
    seed_point(db_session)
    configure_deepseek(monkeypatch)
    client = MockDeepSeekClient([TimeoutError("mock timeout"), deepseek_success_response()])
    api_client.app.dependency_overrides[get_deepseek_http_client] = lambda: client
    try:
        response = api_client.post("/api/v1/ai/generation/candidates", json=request_payload())
    finally:
        api_client.app.dependency_overrides.pop(get_deepseek_http_client, None)
        get_settings.cache_clear()
        get_ai_config_api_service.cache_clear()
    assert response.status_code == 200
    logs = list(db_session.scalars(select(AILog).order_by(AILog.attempt)))
    assert len(client.calls) == 2
    assert [log.attempt for log in logs] == [1, 2]
    assert [log.status for log in logs] == ["timeout", "succeeded"]


def test_mock_401_is_configuration_error_without_retry(api_client, db_session, monkeypatch) -> None:
    seed_point(db_session)
    configure_deepseek(monkeypatch)
    client = MockDeepSeekClient([MockResponse(401, {"error": "test-key invalid"})])
    api_client.app.dependency_overrides[get_deepseek_http_client] = lambda: client
    try:
        response = api_client.post("/api/v1/ai/generation/candidates", json=request_payload())
    finally:
        api_client.app.dependency_overrides.pop(get_deepseek_http_client, None)
        get_settings.cache_clear()
        get_ai_config_api_service.cache_clear()
    assert response.status_code == 503
    assert response.json()["error"]["message"] == "AI_CONFIGURATION_ERROR"
    assert len(client.calls) == 1
    assert db_session.scalar(select(func.count()).select_from(AICandidateQuestion)) == 0
    assert db_session.scalar(select(func.count()).select_from(Question)) == 0
    log = db_session.scalar(select(AILog))
    assert log is not None and log.error_code == "AI_CONFIGURATION_ERROR"
    assert "test-key" not in response.text
    assert "test-key" not in " ".join(str(value) for value in vars(log).values())
