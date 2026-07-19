from datetime import datetime

from pydantic import ConfigDict, Field

from app.schemas.common import SchemaBase, to_camel


class CandidateApiSchema(SchemaBase):
    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        from_attributes=True,
        extra="forbid",
    )


class CandidateReviewRequest(CandidateApiSchema):
    reviewer_id: str = Field(min_length=1, max_length=80)
    comment: str | None = Field(default=None, max_length=2_000)


class AICandidateData(CandidateApiSchema):
    id: str
    generation_batch_id: str
    knowledge_point_id: str
    question_type: str
    difficulty: str
    stem: str
    options: list[dict[str, str]] | None
    standard_answer: str
    explanation: str
    scoring_criteria: list[dict] | None
    key_steps: list[str]
    common_mistakes: list[str]
    total_score: float
    validation_status: str
    quality_score: int
    validation_issues: list[dict]
    candidate_status: str
    reviewer_id: str | None
    review_comment: str | None
    reviewed_at: datetime | None
    published_question_id: str | None
    published_at: datetime | None
    content_hash: str | None
    prompt_version: str | None
    created_at: datetime
    updated_at: datetime


class AICandidateListData(CandidateApiSchema):
    items: list[AICandidateData]
    total: int
