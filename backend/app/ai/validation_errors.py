import re
from typing import Any

from pydantic import ValidationError

from app.schemas.common import to_camel


_SAFE_FIELD_SEGMENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
_REASON_LABELS = {
    "missing": "missing",
    "literal_error": "invalid",
    "extra_forbidden": "extra forbidden",
}


def summarize_validation_error(
    error: ValidationError,
    *,
    limit: int = 10,
) -> list[dict[str, str]]:
    """Return field/type-only diagnostics without copying rejected input values."""
    summaries: list[dict[str, str]] = []
    for item in error.errors(include_url=False, include_context=False, include_input=False)[:limit]:
        summaries.append(
            {
                "field": _safe_field_path(item.get("loc", ())),
                "reason": _safe_reason(item.get("type")),
            }
        )
    return summaries


def format_validation_error_summary(
    error: ValidationError,
    *,
    limit: int = 10,
    max_length: int = 512,
) -> str:
    summary = "; ".join(
        f"{item['field']} {item['reason']}"
        for item in summarize_validation_error(error, limit=limit)
    )
    return summary[:max_length]


def _safe_field_path(location: tuple[Any, ...]) -> str:
    segments: list[str] = []
    for segment in location:
        if isinstance(segment, int):
            segments.append(str(segment))
        elif isinstance(segment, str) and _SAFE_FIELD_SEGMENT.fullmatch(segment):
            segments.append(to_camel(segment))
        else:
            segments.append("field")
    return ".".join(segments) or "output"


def _safe_reason(error_type: object) -> str:
    if not isinstance(error_type, str):
        return "invalid"
    return _REASON_LABELS.get(error_type, "invalid")
