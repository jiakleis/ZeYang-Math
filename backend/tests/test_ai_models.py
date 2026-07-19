import pytest
from sqlalchemy.exc import IntegrityError

from app.models import AIGenerationBatch, AILog


def test_ai_models_can_be_persisted_and_related(db_session) -> None:
    batch = AIGenerationBatch(operation="generateQuestions", provider="fake", model="fake-question-model", status="created")
    db_session.add(batch)
    db_session.flush()
    log = AILog(trace_id="trace-1", generation_batch_id=batch.id, operation="generateQuestions", provider="fake", model="fake-question-model", status="succeeded")
    db_session.add(log)
    db_session.commit()
    assert log.generation_batch_id == batch.id


def test_ai_log_constraints_reject_invalid_attempt(db_session) -> None:
    db_session.add(AILog(trace_id="trace-invalid", operation="healthCheck", provider="fake", model="fake-question-model", status="failed", attempt=0))
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()
