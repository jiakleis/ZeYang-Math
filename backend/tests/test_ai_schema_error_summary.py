import pytest
from pydantic import ValidationError
from sqlalchemy import select

from app.ai import AIQuestionGenerationService, GenerateQuestionsCommand
from app.ai.errors import AIOutputSchemaInvalidError
from app.ai.providers import FakeProvider
from app.ai.schemas import QuestionGenerationOutput
from app.ai.validation_errors import format_validation_error_summary
from app.models import AILog


def _valid_question() -> dict[str, object]:
    return {
        "questionType": "choice",
        "difficulty": "medium",
        "stem": "SECRET_STEM_CONTENT",
        "options": [
            {"key": "A", "content": "SECRET_OPTION_A"},
            {"key": "B", "content": "B"},
            {"key": "C", "content": "C"},
            {"key": "D", "content": "D"},
        ],
        "standardAnswer": "SECRET_ANSWER_CONTENT",
        "explanation": "SECRET_EXPLANATION_CONTENT",
        "scoringCriteria": None,
        "keySteps": [],
        "commonMistakes": [],
        "totalScore": 4,
    }


def _summary(payload: dict[str, object]) -> str:
    with pytest.raises(ValidationError) as captured:
        QuestionGenerationOutput.model_validate(payload)
    return format_validation_error_summary(captured.value)


def test_summary_identifies_missing_schema_version() -> None:
    assert "schemaVersion missing" in _summary({"questions": []})


def test_summary_identifies_missing_candidate_field() -> None:
    question = _valid_question()
    question.pop("standardAnswer")
    summary = _summary({"schemaVersion": "question-generation.v1", "questions": [question]})
    assert "questions.0.standardAnswer missing" in summary


def test_summary_identifies_invalid_question_type() -> None:
    question = _valid_question()
    question["questionType"] = "unknown_type"
    summary = _summary({"schemaVersion": "question-generation.v1", "questions": [question]})
    assert "questions.0.questionType invalid" in summary


def test_summary_never_copies_rejected_values() -> None:
    question = _valid_question()
    question["questionType"] = "SECRET_INVALID_TYPE"
    summary = _summary({"schemaVersion": "question-generation.v1", "questions": [question]})
    for secret in (
        "SECRET_STEM_CONTENT",
        "SECRET_OPTION_A",
        "SECRET_ANSWER_CONTENT",
        "SECRET_EXPLANATION_CONTENT",
        "SECRET_INVALID_TYPE",
    ):
        assert secret not in summary


@pytest.mark.anyio
async def test_generation_log_records_only_safe_schema_summary(db_session) -> None:
    fixture = {"questions": [_valid_question()]}
    provider = FakeProvider(mode="validQuestions", response_fixture=fixture)
    command = GenerateQuestionsCommand.model_validate(
        {
            "knowledge_point_id": "EQU_LINEAR_BASIC",
            "knowledge_point_name": "linear equation",
            "grade_scope": "初一",
            "exam_category": "algebra",
            "category": "equation",
            "difficulty": "medium",
            "question_types": ["choice"],
            "requested_count": 1,
            "prompt_version": "question-generation.v1",
        }
    )

    with pytest.raises(AIOutputSchemaInvalidError):
        await AIQuestionGenerationService(db_session, provider).generate_questions(command)

    log = db_session.scalar(select(AILog))
    assert log is not None
    assert "schemaVersion missing" in (log.error_message or "")
    serialized = " ".join(str(value) for value in vars(log).values())
    for secret in (
        "SECRET_STEM_CONTENT",
        "SECRET_OPTION_A",
        "SECRET_ANSWER_CONTENT",
        "SECRET_EXPLANATION_CONTENT",
    ):
        assert secret not in serialized
