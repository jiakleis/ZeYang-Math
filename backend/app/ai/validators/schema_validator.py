from __future__ import annotations

from collections.abc import Iterable
from typing import Any

from app.ai.schemas import CandidateQuestion

from .models import CandidateValidationIssue


MAX_STEM_LENGTH = 2_000
MAX_EXPLANATION_LENGTH = 4_000
MAX_ANSWER_LENGTH = 2_000
MAX_OPTION_CONTENT_LENGTH = 500
LONG_STEM_WARNING_LENGTH = 500


def _issue(code: str, field: str, message: str, severity: str = "error") -> CandidateValidationIssue:
    return CandidateValidationIssue(code=code, field=field, message=message, severity=severity)  # type: ignore[arg-type]


def _is_blank(value: Any) -> bool:
    return not isinstance(value, str) or not value.strip()


def _blank_list_item(values: Any) -> bool:
    return isinstance(values, Iterable) and not isinstance(values, (str, bytes, dict)) and any(
        _is_blank(value) for value in values
    )


def validate_schema(candidate: CandidateQuestion) -> list[CandidateValidationIssue]:
    issues: list[CandidateValidationIssue] = []
    stem = getattr(candidate, "stem", None)
    explanation = getattr(candidate, "explanation", None)
    answer = getattr(candidate, "standard_answer", None)
    total_score = getattr(candidate, "total_score", None)

    for field, value, code in (
        ("stem", stem, "EMPTY_STEM"),
        ("explanation", explanation, "EMPTY_EXPLANATION"),
        ("standard_answer", answer, "EMPTY_STANDARD_ANSWER"),
    ):
        if _is_blank(value):
            issues.append(_issue(code, field, f"{field} cannot be blank"))

    if not isinstance(total_score, (int, float)) or isinstance(total_score, bool) or total_score <= 0:
        issues.append(_issue("INVALID_TOTAL_SCORE", "total_score", "total_score must be greater than zero"))

    for field, value, maximum in (
        ("stem", stem, MAX_STEM_LENGTH),
        ("explanation", explanation, MAX_EXPLANATION_LENGTH),
        ("standard_answer", answer, MAX_ANSWER_LENGTH),
    ):
        if isinstance(value, str) and len(value) > maximum:
            issues.append(_issue("TEXT_TOO_LONG", field, f"{field} exceeds {maximum} characters"))
    if isinstance(stem, str) and LONG_STEM_WARNING_LENGTH < len(stem) <= MAX_STEM_LENGTH:
        issues.append(_issue("LONG_STEM", "stem", "stem is unusually long", "warning"))

    for field in ("key_steps", "common_mistakes"):
        if _blank_list_item(getattr(candidate, field, None)):
            issues.append(_issue("EMPTY_LIST_ITEM", field, f"{field} cannot contain blank strings"))

    options = getattr(candidate, "options", None)
    if options is not None and not isinstance(options, (list, tuple)):
        issues.append(_issue("INVALID_OPTION_STRUCTURE", "options", "options must be a list"))
    elif options is not None:
        for index, option in enumerate(options):
            key = getattr(option, "key", None)
            content = getattr(option, "content", None)
            if _is_blank(key) or _is_blank(content):
                issues.append(_issue("INVALID_OPTION_STRUCTURE", f"options.{index}", "option key and content are required"))
            elif len(content) > MAX_OPTION_CONTENT_LENGTH:
                issues.append(_issue("TEXT_TOO_LONG", f"options.{index}.content", "option content is too long"))

    criteria = getattr(candidate, "scoring_criteria", None)
    if criteria is not None and not isinstance(criteria, (list, tuple)):
        issues.append(_issue("INVALID_SCORING_CRITERION", "scoring_criteria", "scoring_criteria must be a list"))
    elif criteria is not None:
        for index, criterion in enumerate(criteria):
            criterion_id = getattr(criterion, "criterion_id", None)
            description = getattr(criterion, "description", None)
            score = getattr(criterion, "score", None)
            if _is_blank(criterion_id) or _is_blank(description) or not isinstance(score, (int, float)) or score <= 0:
                issues.append(_issue(
                    "INVALID_SCORING_CRITERION",
                    f"scoring_criteria.{index}",
                    "criterion id, description and positive score are required",
                ))
    return issues
