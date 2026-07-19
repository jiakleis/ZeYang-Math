import pytest
from pydantic import ValidationError
from sqlalchemy import func, select

from app.ai import AIQuestionGenerationService, GenerateQuestionsCommand
from app.ai.errors import (
    AIOutputSchemaInvalidError,
    AIPromptVersionNotFoundError,
    AIProviderError,
)
from app.ai.providers import FakeProvider
from app.models import AIGenerationBatch, AILog, AnswerRecord, PracticeSession, Question


def command(**overrides: object) -> GenerateQuestionsCommand:
    values: dict[str, object] = {
        "knowledge_point_id": "kp-equation-001",
        "knowledge_point_name": "一元一次方程",
        "grade_scope": "初一",
        "exam_category": "代数",
        "category": "方程",
        "difficulty": "medium",
        "question_types": ["choice", "fill", "calculation", "solution"],
        "requested_count": 5,
        "prompt_version": "question-generation.v1",
    }
    values.update(overrides)
    return GenerateQuestionsCommand.model_validate(values)


@pytest.mark.anyio
async def test_complete_generation_pipeline_succeeds(db_session) -> None:
    provider = FakeProvider(mode="validQuestions")
    result = await AIQuestionGenerationService(db_session, provider).generate_questions(command())
    batch = db_session.get(AIGenerationBatch, result.batch_id)
    log = db_session.scalar(select(AILog).where(AILog.generation_batch_id == result.batch_id))

    assert result.status == "succeeded"
    assert (result.requested_count, result.generated_count, result.valid_count, result.invalid_count) == (5, 5, 5, 0)
    assert len(result.candidates) == 5
    assert all(item.validation_result.valid for item in result.candidates)
    assert provider.call_count == 1
    assert provider.last_request is not None
    assert provider.last_request.operation == "generateQuestions"
    assert provider.last_request.schema_version == "question-generation.v1"
    assert provider.last_request.payload["count"] == 5
    assert "一元一次方程" in provider.last_request.payload["userPrompt"]
    assert batch is not None and batch.status == "succeeded"
    assert log is not None and log.status == "succeeded"
    assert log.request_hash and len(log.request_hash) == 64


@pytest.mark.anyio
async def test_partial_provider_output_is_partially_succeeded(db_session) -> None:
    result = await AIQuestionGenerationService(
        db_session, FakeProvider(mode="partialQuestions")
    ).generate_questions(command())
    batch = db_session.get(AIGenerationBatch, result.batch_id)
    assert result.status == "partiallySucceeded"
    assert (result.generated_count, result.valid_count, result.invalid_count) == (3, 3, 0)
    assert batch is not None and batch.status == "partiallySucceeded"


@pytest.mark.anyio
async def test_empty_output_returns_failed_result(db_session) -> None:
    result = await AIQuestionGenerationService(
        db_session, FakeProvider(mode="emptyQuestions")
    ).generate_questions(command())
    batch = db_session.get(AIGenerationBatch, result.batch_id)
    log = db_session.scalar(select(AILog).where(AILog.generation_batch_id == result.batch_id))
    assert result.status == "failed"
    assert (result.generated_count, result.valid_count, result.invalid_count) == (0, 0, 0)
    assert batch is not None and batch.failure_code == "AI_VALIDATION_FAILED"
    assert log is not None and log.status == "validationFailed"
    assert log.error_code == "AI_VALIDATION_FAILED"


@pytest.mark.anyio
async def test_invalid_provider_shape_is_mapped_and_batch_failed(db_session) -> None:
    service = AIQuestionGenerationService(db_session, FakeProvider(mode="invalidJsonShape"))
    with pytest.raises(AIOutputSchemaInvalidError) as error:
        await service.generate_questions(command())
    batch = db_session.scalar(select(AIGenerationBatch))
    log = db_session.scalar(select(AILog))
    assert error.value.code == "AI_OUTPUT_SCHEMA_INVALID"
    assert batch is not None and batch.status == "failed"
    assert batch.failure_code == "AI_OUTPUT_SCHEMA_INVALID"
    assert log is not None and log.error_code == "AI_OUTPUT_SCHEMA_INVALID"


@pytest.mark.anyio
async def test_unknown_prompt_version_preserves_specific_error(db_session) -> None:
    provider = FakeProvider(mode="validQuestions")
    with pytest.raises(AIPromptVersionNotFoundError) as error:
        await AIQuestionGenerationService(db_session, provider).generate_questions(
            command(prompt_version="question-generation.v999")
        )
    batch = db_session.scalar(select(AIGenerationBatch))
    assert error.value.code == "AI_PROMPT_VERSION_NOT_FOUND"
    assert provider.call_count == 0
    assert batch is not None and batch.failure_code == "AI_PROMPT_VERSION_NOT_FOUND"


@pytest.mark.anyio
async def test_provider_failure_is_sanitized_to_provider_error(db_session) -> None:
    with pytest.raises(AIProviderError) as error:
        await AIQuestionGenerationService(db_session, FakeProvider(mode="failure")).generate_questions(command())
    batch = db_session.scalar(select(AIGenerationBatch))
    log = db_session.scalar(select(AILog))
    assert error.value.code == "AI_PROVIDER_ERROR"
    assert str(error.value) == "AI provider request failed"
    assert batch is not None and batch.failure_message == "AI provider request failed"
    assert log is not None and log.error_message == "AI provider request failed"


@pytest.mark.anyio
async def test_generation_does_not_write_learning_tables(db_session) -> None:
    models = (Question, PracticeSession, AnswerRecord)
    before = [db_session.scalar(select(func.count()).select_from(model)) for model in models]
    await AIQuestionGenerationService(db_session, FakeProvider(mode="validQuestions")).generate_questions(command())
    after = [db_session.scalar(select(func.count()).select_from(model)) for model in models]
    assert after == before


def test_command_forbids_sensitive_and_orm_fields() -> None:
    base = command().model_dump()
    for field, value in (
        ("student_name", "泽洋"),
        ("student_info", {"grade": "初一"}),
        ("api_key", "secret"),
        ("orm_object", object()),
    ):
        with pytest.raises(ValidationError):
            GenerateQuestionsCommand.model_validate({**base, field: value})


@pytest.mark.anyio
async def test_log_contains_metadata_but_no_payload_or_sensitive_data(db_session) -> None:
    await AIQuestionGenerationService(db_session, FakeProvider(mode="validQuestions")).generate_questions(command())
    log = db_session.scalar(select(AILog))
    assert log is not None
    assert log.operation == "generateQuestions"
    assert log.provider == "fake"
    assert log.model == "fake-question-model"
    assert log.prompt_version == "question-generation.v1"
    assert log.trace_id
    serialized = " ".join(str(value) for value in vars(log).values())
    assert "systemPrompt" not in serialized
    assert "userPrompt" not in serialized
    assert "Authorization" not in serialized
    assert "secret" not in serialized


@pytest.mark.anyio
async def test_batch_transitions_created_running_completed(db_session) -> None:
    class TrackingService(AIQuestionGenerationService):
        def __init__(self) -> None:
            super().__init__(db_session, FakeProvider(mode="validQuestions"))
            self.states: list[str] = []

        def _create_batch(self, generation_command):
            batch = super()._create_batch(generation_command)
            self.states.append(batch.status)
            return batch

        def _set_batch_status(self, batch, status):
            super()._set_batch_status(batch, status)
            self.states.append(batch.status)

        def _finish_batch(self, batch, **kwargs):
            super()._finish_batch(batch, **kwargs)
            self.states.append(batch.status)

    service = TrackingService()
    result = await service.generate_questions(command())
    assert service.states == ["created", "running", "succeeded"]
    batch = db_session.get(AIGenerationBatch, result.batch_id)
    assert batch is not None
    assert (batch.requested_count, batch.generated_count, batch.valid_count, batch.invalid_count) == (5, 5, 5, 0)
