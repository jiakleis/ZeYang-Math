from typing import Literal

from pydantic import ConfigDict

from app.schemas.common import SchemaBase, to_camel

from .candidate import CandidateQuestion


class QuestionGenerationOutput(SchemaBase):
    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        from_attributes=True,
        extra="forbid",
    )

    schema_version: Literal["question-generation.v1"]
    questions: list[CandidateQuestion]
