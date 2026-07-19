import pytest
from sqlalchemy import func, select

from app.models import AICandidateQuestion, Question
from app.services import AICandidatePublishService
from tests.ai_candidate_test_helpers import make_candidate, seed_candidate_context


def test_approved_candidate_publishes_safe_question(db_session) -> None:
    candidate = make_candidate(db_session, status="approved")
    before = db_session.scalar(select(func.count()).select_from(Question))
    question = AICandidatePublishService(db_session).publish(candidate.id)
    db_session.refresh(candidate)
    assert db_session.scalar(select(func.count()).select_from(Question)) == before + 1
    assert question.id != candidate.id
    assert question.source_type == "ai"
    assert question.validation_status == "valid"
    assert question.generation_batch_id == candidate.generation_batch_id
    assert question.content_hash == candidate.content_hash
    assert candidate.candidate_status == "published"
    assert candidate.published_question_id == question.id


def test_publish_is_idempotent(db_session) -> None:
    candidate = make_candidate(db_session, status="approved")
    service = AICandidatePublishService(db_session)
    first = service.publish(candidate.id)
    second = service.publish(candidate.id)
    assert second.id == first.id
    assert db_session.scalar(select(func.count()).select_from(Question)) == 1


def test_duplicate_content_cannot_publish_twice(db_session) -> None:
    point_batch = seed_candidate_context(db_session, suffix="duplicate")
    first = make_candidate(
        db_session, suffix="duplicate-1", status="approved", stem="相同的题干", context=point_batch,
    )
    second = make_candidate(
        db_session, suffix="duplicate-2", status="approved", stem=" 相同 的 题干 ", context=point_batch,
    )
    service = AICandidatePublishService(db_session)
    service.publish(first.id)
    with pytest.raises(ValueError, match="DUPLICATE_QUESTION"):
        service.publish(second.id)
    assert db_session.scalar(select(func.count()).select_from(Question)) == 1
    assert second.candidate_status == "approved"


@pytest.mark.parametrize(
    ("status", "validation_status", "quality", "error"),
    [
        ("review_pending", "valid", 100, "CANNOT_PUBLISH"),
        ("rejected", "valid", 100, "CANNOT_PUBLISH"),
        ("approved", "invalid", 100, "CANNOT_PUBLISH"),
        ("approved", "valid", 80, "QUALITY_TOO_LOW"),
    ],
)
def test_publish_gate_rejects_unsafe_candidate(
    db_session, status: str, validation_status: str, quality: int, error: str
) -> None:
    candidate = make_candidate(
        db_session, status=status, validation_status=validation_status, quality_score=quality,
    )
    with pytest.raises(ValueError, match=error):
        AICandidatePublishService(db_session).publish(candidate.id)
    assert db_session.scalar(select(func.count()).select_from(Question)) == 0


def test_publish_failure_rolls_back_question_and_candidate(db_session, monkeypatch) -> None:
    candidate = make_candidate(db_session, status="approved")
    service = AICandidatePublishService(db_session)

    def fail_link(*_args, **_kwargs):
        raise RuntimeError("simulated link failure")

    monkeypatch.setattr(service.candidates, "mark_published", fail_link)
    with pytest.raises(RuntimeError, match="simulated"):
        service.publish(candidate.id)
    assert db_session.scalar(select(func.count()).select_from(Question)) == 0
    refreshed = db_session.get(AICandidateQuestion, candidate.id)
    assert refreshed is not None and refreshed.candidate_status == "approved"
