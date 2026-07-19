from app.ai.prompts import PromptContext, PromptRegistry, PromptRenderer


def _render_prompt() -> str:
    context = PromptContext.model_validate(
        {
            "knowledge_point_id": "EQU_LINEAR_BASIC",
            "knowledge_point_name": "linear equation",
            "grade_scope": "初一",
            "exam_category": "algebra",
            "category": "equation",
            "difficulty": "medium",
            "question_types": ["choice"],
            "requested_count": 1,
        }
    )
    definition = PromptRegistry().get("question-generation.v1")
    rendered = PromptRenderer.render(definition, context)
    return f"{rendered.system_prompt}\n{rendered.user_prompt}"


def test_v1_prompt_contains_complete_json_contract() -> None:
    prompt = _render_prompt()
    assert '"schemaVersion": "question-generation.v1"' in prompt
    assert '"questions": [' in prompt
    for field in (
        "questionType",
        "difficulty",
        "stem",
        "options",
        "standardAnswer",
        "explanation",
        "scoringCriteria",
        "keySteps",
        "commonMistakes",
        "totalScore",
    ):
        assert f'"{field}"' in prompt


def test_v1_prompt_contains_explicit_forbidden_output_rules() -> None:
    prompt = _render_prompt()
    for forbidden_field in (
        "candidateId",
        "knowledgePoint",
        "schema_version",
        "question_type",
        "answer",
        "score",
    ):
        assert forbidden_field in prompt
    assert "Markdown" in prompt


def test_v1_prompt_has_no_sensitive_runtime_data() -> None:
    prompt = _render_prompt()
    for sensitive in ("API Key", "Authorization", "studentName", "student_info"):
        assert sensitive not in prompt

