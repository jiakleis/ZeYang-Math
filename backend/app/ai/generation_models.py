from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.ai.schemas import CandidateQuestion
from app.ai.validators import CandidateValidationResult
from app.schemas.entities import Difficulty, PracticeGradeScope, QuestionType


class GenerationModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class GenerateQuestionsCommand(GenerationModel):
    knowledge_point_id: str = Field(min_length=1)
    knowledge_point_name: str = Field(min_length=1)
    grade_scope: PracticeGradeScope
    exam_category: str = Field(min_length=1)
    category: str = Field(min_length=1)
    difficulty: Difficulty
    question_types: tuple[QuestionType, ...] = Field(min_length=1)
    requested_count: int = Field(gt=0)
    prompt_version: str = Field(min_length=1)


class CandidateGenerationResult(GenerationModel):
    candidate: CandidateQuestion
    validation_result: CandidateValidationResult


class QuestionGenerationResult(GenerationModel):
    batch_id: str
    status: Literal["succeeded", "partiallySucceeded", "failed"]
    requested_count: int = Field(ge=0)
    generated_count: int = Field(ge=0)
    valid_count: int = Field(ge=0)
    invalid_count: int = Field(ge=0)
    candidates: tuple[CandidateGenerationResult, ...] = ()


class GenerationBatchResult(GenerationModel):
    batch_id: str
    status: str
    requested_count: int = Field(ge=0)
    generated_count: int = Field(ge=0)
    valid_count: int = Field(ge=0)
    invalid_count: int = Field(ge=0)
    created_at: datetime
    finished_at: datetime | None = None
