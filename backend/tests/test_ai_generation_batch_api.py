from app.ai.generation_service import AIQuestionGenerationService
from app.ai.providers import FakeProvider
from app.api.v1.routes.ai_generation import get_ai_question_generation_service


def request_payload() -> dict[str, object]:
    return {
        "knowledgePointId": "kp-equation-001",
        "knowledgePointName": "一元一次方程",
        "difficulty": "medium",
        "questionTypes": ["choice", "fill", "calculation", "solution"],
        "count": 5,
        "promptVersion": "question-generation.v1",
    }


def test_get_generation_batch_after_creation(api_client, db_session) -> None:
    service = AIQuestionGenerationService(db_session, FakeProvider(mode="validQuestions"))
    api_client.app.dependency_overrides[get_ai_question_generation_service] = lambda: service
    create_response = api_client.post("/api/v1/ai/generation/candidates", json=request_payload())
    batch_id = create_response.json()["data"]["batchId"]

    response = api_client.get(f"/api/v1/ai/generation/batches/{batch_id}")
    assert response.status_code == 200
    data = response.json()["data"]
    assert data == {
        "batchId": batch_id,
        "status": "succeeded",
        "requestedCount": 5,
        "generatedCount": 5,
        "validCount": 5,
        "invalidCount": 0,
        "createdAt": data["createdAt"],
        "finishedAt": data["finishedAt"],
    }
    assert data["createdAt"]
    assert data["finishedAt"]


def test_get_unknown_generation_batch_returns_404(api_client, db_session) -> None:
    service = AIQuestionGenerationService(db_session, FakeProvider())
    api_client.app.dependency_overrides[get_ai_question_generation_service] = lambda: service
    response = api_client.get("/api/v1/ai/generation/batches/not-found")
    assert response.status_code == 404
    assert response.json()["error"]["message"] == "AI_GENERATION_BATCH_NOT_FOUND"
