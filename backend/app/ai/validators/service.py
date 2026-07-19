from collections.abc import Sequence

from app.ai.schemas import CandidateQuestion

from .duplicate_validator import validate_duplicates
from .models import CandidateValidationResult, QuestionGenerationContext
from .rule_validator import validate_rules
from .schema_validator import validate_schema


class CandidateValidationService:
    def validate(
        self,
        candidate: CandidateQuestion,
        context: QuestionGenerationContext,
        accepted_candidates: Sequence[CandidateQuestion] = (),
    ) -> CandidateValidationResult:
        issues = (
            validate_schema(candidate)
            + validate_rules(candidate, context)
            + validate_duplicates(candidate, tuple(accepted_candidates))
        )
        has_error = any(issue.severity == "error" for issue in issues)
        warning_count = sum(issue.severity == "warning" for issue in issues)
        quality_score = 0 if has_error else max(0, 100 - 5 * warning_count)
        return CandidateValidationResult(
            candidate_id=str(getattr(candidate, "candidate_id", "")),
            valid=not has_error,
            quality_score=quality_score,
            issues=tuple(issues),
        )
