import socket

import pytest
from pydantic import ValidationError
from sqlalchemy import func, select

from app.ai.commands import ProviderRequest
from app.ai.providers import FakeProvider
from app.ai.schemas import QuestionGenerationOutput
from app.models import AnswerRecord, PracticeSession, Question


def generation_request(count: int = 5) -> ProviderRequest:
    return ProviderRequest(operation="generateQuestions", payload={
        "count": count,
        "questionTypes": ["choice", "fill", "calculation", "solution"],
        "difficulty": "medium",
    })


@pytest.mark.anyio
async def test_valid_questions_match_count_types_and_difficulty() -> None:
    provider = FakeProvider(mode="validQuestions")
    request = generation_request()
    response = await provider.generate_structured(request)
    output = QuestionGenerationOutput.model_validate(response.data)
    assert len(output.questions) == 5
    assert [item.question_type for item in output.questions] == [
        "choice", "fill", "calculation", "solution", "choice",
    ]
    assert {item.difficulty for item in output.questions} == {"medium"}
    assert all(item.candidate_id for item in output.questions)
    assert provider.call_count == 1
    assert provider.last_request == request
    assert provider.requests == [request]


@pytest.mark.anyio
async def test_partial_questions_returns_at_most_three_valid_candidates() -> None:
    response = await FakeProvider(mode="partialQuestions").generate_structured(generation_request(5))
    output = QuestionGenerationOutput.model_validate(response.data)
    assert len(output.questions) == 3


@pytest.mark.anyio
async def test_empty_questions_returns_valid_empty_generation_output() -> None:
    response = await FakeProvider(mode="emptyQuestions").generate_structured(generation_request())
    output = QuestionGenerationOutput.model_validate(response.data)
    assert output.questions == []


@pytest.mark.anyio
@pytest.mark.parametrize("mode", [
    "invalidJsonShape",
    "missingRequiredField",
    "invalidQuestionType",
    "unexpectedFields",
])
async def test_schema_invalid_modes_are_rejected(mode: str) -> None:
    response = await FakeProvider(mode=mode).generate_structured(generation_request())
    with pytest.raises(ValidationError):
        QuestionGenerationOutput.model_validate(response.data)


@pytest.mark.anyio
async def test_duplicate_options_remain_parseable_for_future_validation() -> None:
    response = await FakeProvider(mode="duplicateOptions").generate_structured(generation_request())
    output = QuestionGenerationOutput.model_validate(response.data)
    options = output.questions[0].options
    assert options is not None
    assert options[0].content == options[1].content


@pytest.mark.anyio
async def test_wrong_choice_answer_remains_parseable_for_future_validation() -> None:
    response = await FakeProvider(mode="wrongChoiceAnswer").generate_structured(generation_request())
    output = QuestionGenerationOutput.model_validate(response.data)
    assert output.questions[0].standard_answer == "E"


@pytest.mark.anyio
async def test_score_mismatch_remains_parseable_for_future_validation() -> None:
    response = await FakeProvider(mode="scoreMismatch").generate_structured(generation_request())
    output = QuestionGenerationOutput.model_validate(response.data)
    candidate = output.questions[0]
    assert candidate.scoring_criteria is not None
    assert sum(item.score for item in candidate.scoring_criteria) != candidate.total_score


@pytest.mark.anyio
async def test_response_fixture_is_deep_copied_between_calls() -> None:
    fixture = {"schemaVersion": "question-generation.v1", "questions": []}
    provider = FakeProvider(mode="validQuestions", response_fixture=fixture)
    first = await provider.generate_structured(generation_request())
    first.data["questions"].append({"mutated": True})
    second = await provider.generate_structured(generation_request())
    assert second.data == fixture
    assert fixture == {"schemaVersion": "question-generation.v1", "questions": []}


@pytest.mark.anyio
async def test_fake_generation_has_no_network_key_or_database_side_effects(monkeypatch, db_session) -> None:
    monkeypatch.setenv("DEEPSEEK_API_KEY", "must-not-be-read")

    def reject_network(*_args, **_kwargs):
        raise AssertionError("FakeProvider attempted network access")

    monkeypatch.setattr(socket, "create_connection", reject_network)
    before = {
        "questions": db_session.scalar(select(func.count()).select_from(Question)),
        "practices": db_session.scalar(select(func.count()).select_from(PracticeSession)),
        "answers": db_session.scalar(select(func.count()).select_from(AnswerRecord)),
    }
    response = await FakeProvider(mode="validQuestions").generate_structured(generation_request())
    assert "must-not-be-read" not in str(response.data)
    after = {
        "questions": db_session.scalar(select(func.count()).select_from(Question)),
        "practices": db_session.scalar(select(func.count()).select_from(PracticeSession)),
        "answers": db_session.scalar(select(func.count()).select_from(AnswerRecord)),
    }
    assert after == before
