import pytest
from sqlalchemy import func, select

from app.ai.generation_service import AIQuestionGenerationService
from app.ai.providers import FakeProvider
from app.api.v1.routes.ai_generation import get_ai_question_generation_service
from app.models import AIGenerationBatch, AILog, AnswerRecord, PracticeSession, Question


def payload(**overrides: object) -> dict[str, object]:
    values: dict[str, object] = {
        "knowledgePointId": "kp-equation-001",
        "knowledgePointName": "一元一次方程",
        "difficulty": "medium",
        "questionTypes": ["choice", "fill", "calculation", "solution"],
        "count": 5,
        "promptVersion": "question-generation.v1",
    }
    values.update(overrides)
    return values


def install_service(api_client, db_session, mode: str) -> FakeProvider:
    provider = FakeProvider(mode=mode)
    api_client.app.dependency_overrides[get_ai_question_generation_service] = lambda: (
        AIQuestionGenerationService(db_session, provider)
    )
    return provider


def test_generate_candidates_success(api_client, db_session) -> None:
    provider = install_service(api_client, db_session, "validQuestions")
    response = api_client.post("/api/v1/ai/generation/candidates", json=payload())
    assert response.status_code == 200
    body = response.json()
    data = body["data"]
    assert body["success"] is True
    assert data["status"] == "succeeded"
    assert (data["requestedCount"], data["generatedCount"], data["validCount"], data["invalidCount"]) == (5, 5, 5, 0)
    assert len(data["candidates"]) == 5
    candidate = data["candidates"][0]
    assert set(candidate) == {
        "candidateId", "questionType", "difficulty", "stem", "options",
        "standardAnswer", "explanation", "keySteps", "commonMistakes",
        "totalScore", "validation",
    }
    assert candidate["validation"]["valid"] is True
    assert provider.call_count == 1
    assert db_session.scalar(select(func.count()).select_from(AIGenerationBatch)) == 1
    assert db_session.scalar(select(func.count()).select_from(AILog)) == 1
    assert "systemPrompt" not in response.text
    assert "userPrompt" not in response.text
    assert "provider" not in response.text.lower()


def test_generate_candidates_partial_success(api_client, db_session) -> None:
    install_service(api_client, db_session, "partialQuestions")
    response = api_client.post("/api/v1/ai/generation/candidates", json=payload())
    assert response.status_code == 200
    assert response.json()["data"]["status"] == "partiallySucceeded"
    assert response.json()["data"]["validCount"] == 3


def test_generate_candidates_empty_output_failed(api_client, db_session) -> None:
    install_service(api_client, db_session, "emptyQuestions")
    response = api_client.post("/api/v1/ai/generation/candidates", json=payload())
    assert response.status_code == 200
    data = response.json()["data"]
    assert data["status"] == "failed"
    assert data["validCount"] == 0
    assert data["candidates"] == []


@pytest.mark.parametrize(
    "overrides",
    [
        {"count": 0},
        {"count": 21},
        {"questionTypes": []},
        {"difficulty": "extreme"},
        {"unknownField": "test"},
        {"apiKey": "test"},
        {"token": "test"},
        {"password": "test"},
        {"session": "test"},
        {"studentName": "泽洋"},
    ],
)
def test_invalid_or_sensitive_request_fields_return_400(api_client, overrides) -> None:
    response = api_client.post("/api/v1/ai/generation/candidates", json=payload(**overrides))
    assert response.status_code == 400
    assert response.json()["error"]["message"] == "VALIDATION_ERROR"


def test_unknown_prompt_version_returns_400(api_client, db_session) -> None:
    install_service(api_client, db_session, "validQuestions")
    response = api_client.post(
        "/api/v1/ai/generation/candidates",
        json=payload(promptVersion="question-generation.v999"),
    )
    assert response.status_code == 400
    assert response.json()["error"]["message"] == "AI_PROMPT_VERSION_NOT_FOUND"


def test_generation_api_does_not_modify_learning_tables(api_client, db_session) -> None:
    install_service(api_client, db_session, "validQuestions")
    models = (Question, PracticeSession, AnswerRecord)
    before = [db_session.scalar(select(func.count()).select_from(model)) for model in models]
    response = api_client.post("/api/v1/ai/generation/candidates", json=payload())
    after = [db_session.scalar(select(func.count()).select_from(model)) for model in models]
    assert response.status_code == 200
    assert after == before
