from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.entities import Difficulty, QuestionType


class ValidationModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class CandidateValidationIssue(ValidationModel):
    code: str = Field(min_length=1)
    field: str = Field(min_length=1)
    message: str = Field(min_length=1)
    severity: Literal["error", "warning"]


class CandidateValidationResult(ValidationModel):
    candidate_id: str
    valid: bool
    quality_score: int = Field(ge=0, le=100)
    issues: tuple[CandidateValidationIssue, ...] = ()


class QuestionGenerationContext(ValidationModel):
    requested_difficulty: Difficulty
    allowed_question_types: tuple[QuestionType, ...] = Field(min_length=1)
    supported_question_types: tuple[QuestionType, ...] = Field(min_length=1)
