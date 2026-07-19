import pytest
from sqlalchemy.exc import IntegrityError

from app.models import AICandidateQuestion
from tests.ai_candidate_test_helpers import make_candidate


def test_candidate_model_persists_all_lifecycle_fields(db_session) -> None:
    candidate = make_candidate(db_session)
    stored = db_session.get(AICandidateQuestion, candidate.id)
    assert stored is not None
    assert stored.validation_status == "valid"
    assert stored.candidate_status == "review_pending"
    assert stored.quality_score == 100
    assert stored.published_question_id is None


def test_candidate_model_rejects_invalid_status(db_session) -> None:
    candidate = make_candidate(db_session)
    candidate.candidate_status = "directlyPublished"
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()
