import pytest
from sqlalchemy import func, select

from app.models import Question
from app.services import AICandidateReviewService
from tests.ai_candidate_test_helpers import make_candidate


def test_review_pending_candidate_can_be_approved(db_session) -> None:
    candidate = make_candidate(db_session)
    approved = AICandidateReviewService(db_session).approve(candidate.id, "teacher-1", "内容正确")
    assert approved.candidate_status == "approved"
    assert approved.reviewer_id == "teacher-1"
    assert approved.reviewed_at is not None


def test_generated_candidate_cannot_be_approved(db_session) -> None:
    candidate = make_candidate(db_session, status="generated")
    with pytest.raises(ValueError, match="CANNOT_APPROVE"):
        AICandidateReviewService(db_session).approve(candidate.id, "teacher-1")


def test_rejected_candidate_does_not_create_question(db_session) -> None:
    candidate = make_candidate(db_session)
    before = db_session.scalar(select(func.count()).select_from(Question))
    rejected = AICandidateReviewService(db_session).reject(candidate.id, "teacher-1", "题意不清")
    assert rejected.candidate_status == "rejected"
    assert db_session.scalar(select(func.count()).select_from(Question)) == before
