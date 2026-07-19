from datetime import datetime

from pydantic import ConfigDict, Field

from app.schemas.common import SchemaBase, to_camel
from app.schemas.entities import Difficulty, QuestionType


class StrictApiSchema(SchemaBase):
    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        from_attributes=True,
        extra="forbid",
    )


class GenerateCandidatesRequest(StrictApiSchema):
    knowledge_point_id: str = Field(min_length=1)
    knowledge_point_name: str = Field(min_length=1)
    difficulty: Difficulty
    question_types: list[QuestionType] = Field(min_length=1)
    count: int = Field(gt=0, le=20)
    prompt_version: str = Field(min_length=1)


class CandidateOptionResponse(StrictApiSchema):
    key: str
    content: str


class CandidateValidationIssueResponse(StrictApiSchema):
    code: str
    field: str
    message: str
    severity: str


class CandidateValidationResponse(StrictApiSchema):
    candidate_id: str
    valid: bool
    quality_score: int
    issues: list[CandidateValidationIssueResponse]


class CandidateResponse(StrictApiSchema):
    candidate_id: str
    question_type: QuestionType
    difficulty: Difficulty
    stem: str
    options: list[CandidateOptionResponse] | None
    standard_answer: str
    explanation: str
    key_steps: list[str]
    common_mistakes: list[str]
    total_score: float
    validation: CandidateValidationResponse


class GenerateCandidatesResponse(StrictApiSchema):
    batch_id: str
    status: str
    requested_count: int
    generated_count: int
    valid_count: int
    invalid_count: int
    candidates: list[CandidateResponse]


class GenerationBatchResponse(StrictApiSchema):
    batch_id: str
    status: str
    requested_count: int
    generated_count: int
    valid_count: int
    invalid_count: int
    created_at: datetime
    finished_at: datetime | None
