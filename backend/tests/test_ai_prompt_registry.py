from dataclasses import FrozenInstanceError

import pytest
from pydantic import ValidationError

from app.ai.errors import AIPromptVersionNotFoundError
from app.ai.prompts import (
    PromptContext,
    PromptDefinition,
    PromptRegistry,
    PromptRenderer,
    calculate_prompt_hash,
)


def prompt_context(**overrides: object) -> PromptContext:
    values: dict[str, object] = {
        "knowledge_point_id": "kp-equation-001",
        "knowledge_point_name": "一元一次方程",
        "grade_scope": "初一",
        "exam_category": "代数",
        "category": "方程",
        "difficulty": "medium",
        "question_types": ["choice", "calculation"],
        "requested_count": 5,
        "ai_prompt_hint": "包含移项步骤",
        "ai_restriction": "避免超纲知识",
    }
    values.update(overrides)
    return PromptContext.model_validate(values)


def test_registry_gets_exact_v1_definition() -> None:
    definition = PromptRegistry().get("question-generation.v1")
    assert definition.version == "question-generation.v1"
    assert definition.operation == "generateQuestions"
    assert definition.output_schema_version == "question-generation.v1"
    assert definition.system_template
    assert definition.user_template


@pytest.mark.parametrize("version", ["question-generation.v2", "latest", "current", "default"])
def test_registry_rejects_unknown_versions_without_fallback(version: str) -> None:
    with pytest.raises(AIPromptVersionNotFoundError) as error:
        PromptRegistry().get(version)
    assert error.value.code == "AI_PROMPT_VERSION_NOT_FOUND"


def test_prompt_definition_is_immutable() -> None:
    definition = PromptRegistry().get("question-generation.v1")
    with pytest.raises(FrozenInstanceError):
        definition.version = "question-generation.v2"  # type: ignore[misc]


@pytest.mark.parametrize("version", ["latest", "current", "default", "question-generation"])
def test_prompt_definition_requires_explicit_version(version: str) -> None:
    with pytest.raises(ValueError):
        PromptDefinition(
            version=version,
            operation="generateQuestions",
            system_template="system",
            user_template="user",
            output_schema_version="question-generation.v1",
        )


def test_renderer_includes_required_generation_context() -> None:
    definition = PromptRegistry().get("question-generation.v1")
    rendered = PromptRenderer.render(definition, prompt_context())
    assert "一元一次方程" in rendered.user_prompt
    assert "medium" in rendered.user_prompt
    assert "5" in rendered.user_prompt
    assert "choice, calculation" in rendered.user_prompt
    assert rendered.version == "question-generation.v1"
    assert rendered.schema_version == "question-generation.v1"


def test_prompt_context_forbids_sensitive_and_database_fields() -> None:
    base = prompt_context().model_dump()
    for field, value in (
        ("student_name", "泽洋同学"),
        ("api_key", "secret-key"),
        ("answer_record", {"answer": "42"}),
        ("database_object", object()),
    ):
        with pytest.raises(ValidationError):
            PromptContext.model_validate({**base, field: value})


def test_rendered_prompt_does_not_contain_sensitive_concepts() -> None:
    rendered = PromptRenderer.render(
        PromptRegistry().get("question-generation.v1"),
        prompt_context(),
    )
    combined = f"{rendered.system_prompt}\n{rendered.user_prompt}"
    assert "学生姓名" not in combined
    assert "API Key" not in combined
    assert "AnswerRecord" not in combined
    assert "数据库对象" not in combined


def test_prompt_hash_is_stable_for_identical_input() -> None:
    context = prompt_context()
    first = calculate_prompt_hash("question-generation.v1", context)
    second = calculate_prompt_hash("question-generation.v1", context)
    assert first == second
    assert len(first) == 64


def test_prompt_hash_changes_with_version() -> None:
    context = prompt_context()
    assert calculate_prompt_hash("question-generation.v1", context) != calculate_prompt_hash(
        "question-generation.v2", context
    )


def test_prompt_hash_changes_with_knowledge_point() -> None:
    first = calculate_prompt_hash("question-generation.v1", prompt_context())
    second = calculate_prompt_hash(
        "question-generation.v1",
        prompt_context(knowledge_point_id="kp-geometry-002"),
    )
    assert first != second
