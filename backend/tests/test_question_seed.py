from sqlalchemy import func, select

from app.database.seed import import_knowledge_seed, import_question_seed, load_question_seed
from app.models import KnowledgePoint, Question


def test_question_seed_covers_all_knowledge_points_and_types(db_session) -> None:
    import_knowledge_seed(db_session)
    questions = load_question_seed()
    knowledge_ids = set(db_session.scalars(select(KnowledgePoint.id)))
    assert {question.knowledge_point_id for question in questions} == knowledge_ids
    assert {question.question_type for question in questions} == {
        "choice", "fill", "calculation", "solution"
    }


def test_question_seed_is_idempotent(db_session) -> None:
    import_knowledge_seed(db_session)
    first = import_question_seed(db_session)
    second = import_question_seed(db_session)
    count = db_session.scalar(select(func.count()).select_from(Question))
    assert first.inserted == first.total
    assert second.inserted == 0
    assert second.updated == first.total
    assert count == first.total
