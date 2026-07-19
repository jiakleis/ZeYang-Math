import pytest
from sqlalchemy import func, select

from app.ai import AIQuestionGenerationService, GenerateQuestionsCommand
from app.ai.providers import FakeProvider
from app.models import AICandidateQuestion, Question
from app.services import AICandidateService
from tests.ai_candidate_test_helpers import make_candidate, seed_candidate_context


@pytest.mark.anyio
async def test_generation_result_is_persisted_without_question(db_session) -> None:
    point, _ = seed_candidate_context(db_session, suffix="generation")
    # The generation service creates its own batch; the helper batch is unrelated.
    before_questions = db_session.scalar(select(func.count()).select_from(Question))
    service = AIQuestionGenerationService(
        db_session,
        FakeProvider(mode="validQuestions"),
        candidate_service=AICandidateService(db_session),
    )
    result = await service.generate_questions(GenerateQuestionsCommand(
        knowledge_point_id=point.id,
        knowledge_point_name=point.name,
        grade_scope="初一",
        exam_category=point.exam_category,
        category=point.category,
        difficulty="medium",
        question_types=("choice",),
        requested_count=1,
        prompt_version="question-generation.v1",
    ))
    candidates = list(db_session.scalars(
        select(AICandidateQuestion).where(AICandidateQuestion.generation_batch_id == result.batch_id)
    ))
    assert len(candidates) == 1
    assert candidates[0].candidate_status == "review_pending"
    assert db_session.scalar(select(func.count()).select_from(Question)) == before_questions


def test_illegal_state_transition_is_rejected(db_session) -> None:
    candidate = make_candidate(db_session, status="generated")
    with pytest.raises(ValueError, match="INVALID_STATE_TRANSITION"):
        AICandidateService(db_session).move_to_review_pending(candidate.id)


def test_validated_candidate_can_move_to_review_pending(db_session) -> None:
    candidate = make_candidate(db_session, status="validated")
    updated = AICandidateService(db_session).move_to_review_pending(candidate.id)
    assert updated.candidate_status == "review_pending"
