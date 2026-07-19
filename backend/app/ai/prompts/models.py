from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
import json
import re

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.schemas.entities import Difficulty, PracticeGradeScope, QuestionType


_VERSION_PATTERN = re.compile(r"^[a-z][a-z0-9-]*\.v[1-9][0-9]*$")
_FORBIDDEN_VERSION_ALIASES = frozenset({"latest", "current", "default"})


@dataclass(frozen=True, slots=True)
class PromptDefinition:
    version: str
    operation: str
    system_template: str
    user_template: str
    output_schema_version: str

    def __post_init__(self) -> None:
        values = (
            self.version,
            self.operation,
            self.system_template,
            self.user_template,
            self.output_schema_version,
        )
        if any(not value.strip() for value in values):
            raise ValueError("Prompt definition fields cannot be blank")
        if self.version in _FORBIDDEN_VERSION_ALIASES or not _VERSION_PATTERN.fullmatch(self.version):
            raise ValueError("Prompt version must be an explicit immutable version")


class PromptContext(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    knowledge_point_id: str
    knowledge_point_name: str
    grade_scope: PracticeGradeScope
    exam_category: str
    category: str
    difficulty: Difficulty
    question_types: tuple[QuestionType, ...] = Field(min_length=1)
    requested_count: int = Field(gt=0)
    ai_prompt_hint: str | None = None
    ai_restriction: str | None = None

    @field_validator(
        "knowledge_point_id",
        "knowledge_point_name",
        "exam_category",
        "category",
    )
    @classmethod
    def reject_blank_text(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("value cannot be blank")
        return value


@dataclass(frozen=True, slots=True)
class RenderedPrompt:
    system_prompt: str
    user_prompt: str
    version: str
    schema_version: str


class PromptRenderer:
    @staticmethod
    def render(definition: PromptDefinition, context: PromptContext) -> RenderedPrompt:
        values = {
            "knowledge_point_id": context.knowledge_point_id,
            "knowledge_point_name": context.knowledge_point_name,
            "grade_scope": context.grade_scope,
            "exam_category": context.exam_category,
            "category": context.category,
            "difficulty": context.difficulty,
            "question_types": ", ".join(context.question_types),
            "requested_count": context.requested_count,
            "ai_prompt_hint": context.ai_prompt_hint or "无",
            "ai_restriction": context.ai_restriction or "无",
            "output_schema_version": definition.output_schema_version,
        }
        return RenderedPrompt(
            system_prompt=definition.system_template.format_map(values),
            user_prompt=definition.user_template.format_map(values),
            version=definition.version,
            schema_version=definition.output_schema_version,
        )


def calculate_prompt_hash(prompt_version: str, context: PromptContext) -> str:
    payload = {
        "prompt_version": prompt_version,
        "knowledge_point_id": context.knowledge_point_id,
        "difficulty": context.difficulty,
        "question_types": list(context.question_types),
        "requested_count": context.requested_count,
    }
    canonical = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return sha256(canonical.encode("utf-8")).hexdigest()
