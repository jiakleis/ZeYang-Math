import re
import unicodedata

from app.ai.schemas import CandidateQuestion

from .models import CandidateValidationIssue


_NON_WORD = re.compile(r"[^\w]+", re.UNICODE)


def normalize_text(value: str) -> str:
    normalized = unicodedata.normalize("NFKC", value).casefold().strip()
    return _NON_WORD.sub("", normalized)


def _option_signature(candidate: CandidateQuestion) -> tuple[tuple[str, str], ...] | None:
    options = getattr(candidate, "options", None)
    if not options:
        return None
    return tuple(
        (normalize_text(str(getattr(option, "key", ""))), normalize_text(str(getattr(option, "content", ""))))
        for option in options
    )


def validate_duplicates(
    candidate: CandidateQuestion,
    accepted_candidates: tuple[CandidateQuestion, ...],
) -> list[CandidateValidationIssue]:
    issues: list[CandidateValidationIssue] = []
    stem = normalize_text(str(getattr(candidate, "stem", "")))
    answer = normalize_text(str(getattr(candidate, "standard_answer", "")))
    options = _option_signature(candidate)
    existing_stems = {normalize_text(str(getattr(item, "stem", ""))) for item in accepted_candidates}
    existing_pairs = {
        (
            normalize_text(str(getattr(item, "stem", ""))),
            normalize_text(str(getattr(item, "standard_answer", ""))),
        )
        for item in accepted_candidates
    }
    existing_options = {_option_signature(item) for item in accepted_candidates}

    if stem and stem in existing_stems:
        issues.append(CandidateValidationIssue(
            code="DUPLICATE_STEM", field="stem", message="stem duplicates an accepted candidate", severity="error",
        ))
    if options is not None and options in existing_options:
        issues.append(CandidateValidationIssue(
            code="DUPLICATE_OPTIONS", field="options", message="options duplicate an accepted candidate", severity="error",
        ))
    if stem and answer and (stem, answer) in existing_pairs:
        issues.append(CandidateValidationIssue(
            code="DUPLICATE_STEM_ANSWER",
            field="standard_answer",
            message="stem and answer duplicate an accepted candidate",
            severity="error",
        ))
    return issues
