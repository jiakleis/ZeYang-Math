from copy import deepcopy

import pytest

from app.ai.schemas import CandidateQuestion
from app.ai.validators import CandidateValidationService, QuestionGenerationContext


def context(**overrides: object) -> QuestionGenerationContext:
    values: dict[str, object] = {
        "requested_difficulty": "medium",
        "allowed_question_types": ["choice", "fill", "calculation", "solution"],
        "supported_question_types": ["choice", "fill", "calculation", "solution"],
    }
    values.update(overrides)
    return QuestionGenerationContext.model_validate(values)


def candidate_payload(question_type: str = "fill", **overrides: object) -> dict[str, object]:
    payload: dict[str, object] = {
        "questionType": question_type,
        "difficulty": "medium",
        "stem": "计算方程 x + 1 = 3。",
        "standardAnswer": "x=2",
        "explanation": "移项后计算得到 x=2。",
        "keySteps": [],
        "commonMistakes": [],
        "totalScore": 4,
    }
    if question_type == "choice":
        payload.update({
            "options": [
                {"key": "A", "content": "x=1"},
                {"key": "B", "content": "x=2"},
                {"key": "C", "content": "x=3"},
                {"key": "D", "content": "x=4"},
            ],
            "standardAnswer": "B",
        })
    if question_type == "solution":
        payload.update({
            "keySteps": ["移项", "合并同类项"],
            "scoringCriteria": [
                {"criterionId": "step-1", "description": "正确移项", "score": 2},
                {"criterionId": "step-2", "description": "答案正确", "score": 2},
            ],
        })
    payload.update(overrides)
    return payload


def candidate(question_type: str = "fill", **overrides: object) -> CandidateQuestion:
    return CandidateQuestion.model_validate(candidate_payload(question_type, **overrides))


def issue_codes(result: object) -> set[str]:
    return {issue.code for issue in result.issues}  # type: ignore[attr-defined]


def test_valid_candidate_scores_100() -> None:
    result = CandidateValidationService().validate(candidate(), context(), [])
    assert result.valid is True
    assert result.quality_score == 100
    assert result.issues == ()


@pytest.mark.parametrize(
    ("field", "value", "code"),
    [
        ("stem", " ", "EMPTY_STEM"),
        ("standard_answer", "", "EMPTY_STANDARD_ANSWER"),
        ("explanation", "", "EMPTY_EXPLANATION"),
        ("total_score", 0, "INVALID_TOTAL_SCORE"),
    ],
)
def test_schema_validator_rejects_invalid_required_values(field: str, value: object, code: str) -> None:
    invalid = candidate().model_copy(update={field: value})
    result = CandidateValidationService().validate(invalid, context(), [])
    assert result.valid is False
    assert result.quality_score == 0
    assert code in issue_codes(result)


def test_schema_validator_rejects_invalid_option_structure() -> None:
    invalid = candidate("choice").model_copy(update={"options": "invalid"})
    result = CandidateValidationService().validate(invalid, context(), [])
    assert "INVALID_OPTION_STRUCTURE" in issue_codes(result)
    assert result.valid is False


def test_long_but_allowed_stem_produces_warning_and_score_95() -> None:
    item = candidate(stem="题" * 501)
    result = CandidateValidationService().validate(item, context(), [])
    assert result.valid is True
    assert result.quality_score == 95
    assert "LONG_STEM" in issue_codes(result)


def test_difficulty_must_match_request() -> None:
    result = CandidateValidationService().validate(candidate(difficulty="hard"), context(), [])
    assert "INVALID_DIFFICULTY" in issue_codes(result)
    assert result.valid is False


def test_allowed_question_type_passes() -> None:
    result = CandidateValidationService().validate(
        candidate("fill"), context(allowed_question_types=["fill"]), []
    )
    assert result.valid is True


def test_disallowed_question_type_fails() -> None:
    result = CandidateValidationService().validate(
        candidate("fill"), context(allowed_question_types=["choice"]), []
    )
    assert "QUESTION_TYPE_NOT_ALLOWED" in issue_codes(result)


def test_unsupported_knowledge_point_question_type_fails() -> None:
    result = CandidateValidationService().validate(
        candidate("fill"), context(supported_question_types=["choice"]), []
    )
    assert "QUESTION_TYPE_NOT_SUPPORTED" in issue_codes(result)


def test_valid_four_option_choice_passes() -> None:
    assert CandidateValidationService().validate(candidate("choice"), context(), []).valid is True


def test_choice_without_options_fails() -> None:
    result = CandidateValidationService().validate(candidate("choice").model_copy(update={"options": None}), context(), [])
    assert "INVALID_CHOICE_STRUCTURE" in issue_codes(result)


def test_choice_with_duplicate_content_fails() -> None:
    payload = candidate_payload("choice")
    options = deepcopy(payload["options"])
    options[1]["content"] = options[0]["content"]  # type: ignore[index]
    result = CandidateValidationService().validate(candidate("choice", options=options), context(), [])
    assert "INVALID_CHOICE_STRUCTURE" in issue_codes(result)


def test_choice_answer_must_exist_in_options() -> None:
    result = CandidateValidationService().validate(candidate("choice", standardAnswer="E"), context(), [])
    assert "INVALID_CHOICE_ANSWER" in issue_codes(result)


def test_valid_fill_passes() -> None:
    assert CandidateValidationService().validate(candidate("fill"), context(), []).valid is True


def test_fill_with_options_fails() -> None:
    result = CandidateValidationService().validate(
        candidate("fill", options=[{"key": "A", "content": "2"}]), context(), []
    )
    assert "FILL_HAS_OPTIONS" in issue_codes(result)


def test_solution_with_complete_scoring_passes() -> None:
    assert CandidateValidationService().validate(candidate("solution"), context(), []).valid is True


def test_solution_without_scoring_fails() -> None:
    result = CandidateValidationService().validate(
        candidate("solution").model_copy(update={"scoring_criteria": None}), context(), []
    )
    assert "MISSING_SCORING_CRITERIA" in issue_codes(result)


def test_solution_score_mismatch_fails() -> None:
    result = CandidateValidationService().validate(candidate("solution", totalScore=5), context(), [])
    assert "SCORE_MISMATCH" in issue_codes(result)


def test_duplicate_stem_in_current_batch_fails() -> None:
    accepted = candidate(stem="求 x + 1 = 3 的解。")
    duplicate = candidate(stem=" 求  X+1=3 的解! ")
    result = CandidateValidationService().validate(duplicate, context(), [accepted])
    assert "DUPLICATE_STEM" in issue_codes(result)
    assert result.valid is False


def test_different_stem_is_not_duplicate() -> None:
    accepted = candidate(stem="求 x + 1 = 3 的解。")
    distinct = candidate(stem="求 x + 2 = 6 的解。", standardAnswer="x=4")
    result = CandidateValidationService().validate(distinct, context(), [accepted])
    assert not any(code.startswith("DUPLICATE_") for code in issue_codes(result))
    assert result.valid is True


def test_validation_does_not_modify_candidate() -> None:
    item = candidate("solution")
    before = deepcopy(item.model_dump())
    CandidateValidationService().validate(item, context(), [candidate(stem="另一道题")])
    assert item.model_dump() == before
