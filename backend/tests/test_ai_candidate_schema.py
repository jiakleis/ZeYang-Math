import pytest
from pydantic import ValidationError

from app.ai.schemas import CandidateQuestion, QuestionGenerationOutput, QuestionOption, ScoringCriterion


def candidate_payload(question_type: str) -> dict:
    payload = {
        "questionType": question_type,
        "difficulty": "medium",
        "stem": "解答测试题目",
        "standardAnswer": "2",
        "explanation": "根据题意计算可得2。",
        "keySteps": [],
        "commonMistakes": [],
        "totalScore": 4,
    }
    if question_type == "choice":
        payload["options"] = [
            {"key": "A", "content": "1"},
            {"key": "B", "content": "2"},
        ]
        payload["standardAnswer"] = "B"
    if question_type in {"calculation", "solution"}:
        payload["keySteps"] = ["列式", "计算"]
        payload["scoringCriteria"] = [
            {"criterionId": "step-1", "description": "列式正确", "score": 2},
            {"criterionId": "step-2", "description": "结果正确", "score": 2},
        ]
    return payload


@pytest.mark.parametrize("question_type", ["choice", "fill", "calculation", "solution"])
def test_candidate_question_accepts_supported_question_types(question_type: str) -> None:
    candidate = CandidateQuestion.model_validate(candidate_payload(question_type))
    assert candidate.question_type == question_type
    assert candidate.candidate_id


@pytest.mark.parametrize("missing_field", ["stem", "standardAnswer"])
def test_candidate_question_rejects_missing_required_text(missing_field: str) -> None:
    payload = candidate_payload("fill")
    payload.pop(missing_field)
    with pytest.raises(ValidationError):
        CandidateQuestion.model_validate(payload)


@pytest.mark.parametrize("score", [0, -1])
def test_candidate_question_rejects_non_positive_total_score(score: float) -> None:
    payload = candidate_payload("fill")
    payload["totalScore"] = score
    with pytest.raises(ValidationError):
        CandidateQuestion.model_validate(payload)


def test_candidate_question_rejects_invalid_question_type() -> None:
    payload = candidate_payload("fill")
    payload["questionType"] = "essay"
    with pytest.raises(ValidationError):
        CandidateQuestion.model_validate(payload)


def test_candidate_question_rejects_invalid_difficulty() -> None:
    payload = candidate_payload("fill")
    payload["difficulty"] = "extreme"
    with pytest.raises(ValidationError):
        CandidateQuestion.model_validate(payload)


def test_candidate_question_rejects_unknown_fields() -> None:
    payload = candidate_payload("fill")
    payload["abc"] = "123"
    with pytest.raises(ValidationError):
        CandidateQuestion.model_validate(payload)


def test_candidate_id_cannot_come_from_provider_output() -> None:
    payload = candidate_payload("fill")
    payload["candidateId"] = "provider-id"
    with pytest.raises(ValidationError):
        CandidateQuestion.model_validate(payload)


def test_option_and_scoring_criterion_apply_strict_rules() -> None:
    with pytest.raises(ValidationError):
        QuestionOption.model_validate({"key": " ", "content": "A"})
    with pytest.raises(ValidationError):
        ScoringCriterion.model_validate({"criterionId": "c1", "description": "步骤", "score": 0})


def test_generation_output_accepts_only_v1_schema() -> None:
    output = QuestionGenerationOutput.model_validate({
        "schemaVersion": "question-generation.v1",
        "questions": [candidate_payload("choice")],
    })
    assert output.schema_version == "question-generation.v1"
    assert len(output.questions) == 1


def test_generation_output_rejects_other_versions_and_unknown_fields() -> None:
    with pytest.raises(ValidationError):
        QuestionGenerationOutput.model_validate({"schemaVersion": "question-generation.v2", "questions": []})
    with pytest.raises(ValidationError):
        QuestionGenerationOutput.model_validate({"schemaVersion": "question-generation.v1", "questions": [], "unknown": True})
