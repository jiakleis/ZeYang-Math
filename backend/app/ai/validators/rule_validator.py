from math import fsum, isclose

from app.ai.schemas import CandidateQuestion

from .models import CandidateValidationIssue, QuestionGenerationContext


def _error(code: str, field: str, message: str) -> CandidateValidationIssue:
    return CandidateValidationIssue(code=code, field=field, message=message, severity="error")


def validate_rules(
    candidate: CandidateQuestion,
    context: QuestionGenerationContext,
) -> list[CandidateValidationIssue]:
    issues: list[CandidateValidationIssue] = []
    question_type = getattr(candidate, "question_type", None)

    if getattr(candidate, "difficulty", None) != context.requested_difficulty:
        issues.append(_error("INVALID_DIFFICULTY", "difficulty", "difficulty does not match the request"))
    if question_type not in context.allowed_question_types:
        issues.append(_error("QUESTION_TYPE_NOT_ALLOWED", "question_type", "question type is not allowed by the request"))
    if question_type not in context.supported_question_types:
        issues.append(_error("QUESTION_TYPE_NOT_SUPPORTED", "question_type", "knowledge point does not support this question type"))

    options = getattr(candidate, "options", None)
    answer = getattr(candidate, "standard_answer", "")
    if question_type == "choice":
        if not isinstance(options, (list, tuple)) or len(options) != 4:
            issues.append(_error("INVALID_CHOICE_STRUCTURE", "options", "choice questions require four options"))
        else:
            keys = [str(getattr(option, "key", "")).strip().upper() for option in options]
            contents = [str(getattr(option, "content", "")).strip().casefold() for option in options]
            if keys != ["A", "B", "C", "D"] or len(set(keys)) != 4 or len(set(contents)) != 4:
                issues.append(_error("INVALID_CHOICE_STRUCTURE", "options", "choice options must have unique A/B/C/D keys and content"))
            if str(answer).strip().upper() not in keys:
                issues.append(_error("INVALID_CHOICE_ANSWER", "standard_answer", "choice answer must reference an existing option"))
    elif question_type == "fill":
        if options is not None:
            issues.append(_error("FILL_HAS_OPTIONS", "options", "fill questions cannot have options"))
    elif question_type in {"calculation", "solution"}:
        if options is not None:
            issues.append(_error("INVALID_QUESTION_STRUCTURE", "options", f"{question_type} questions cannot have options"))

    if question_type == "solution":
        criteria = getattr(candidate, "scoring_criteria", None)
        key_steps = getattr(candidate, "key_steps", None)
        if not key_steps or not criteria:
            issues.append(_error(
                "MISSING_SCORING_CRITERIA",
                "scoring_criteria",
                "solution questions require key steps and scoring criteria",
            ))
        elif not isclose(
            fsum(float(getattr(item, "score", 0)) for item in criteria),
            float(getattr(candidate, "total_score", 0)),
            rel_tol=0,
            abs_tol=1e-9,
        ):
            issues.append(_error("SCORE_MISMATCH", "total_score", "criterion scores must equal total_score"))
    return issues
