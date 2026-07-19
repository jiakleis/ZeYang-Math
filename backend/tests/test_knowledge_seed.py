from sqlalchemy import func, select

from app.database.seed import import_knowledge_seed, load_knowledge_seed
from app.models import KnowledgePoint


def test_seed_file_contains_complete_grade_coverage() -> None:
    points = load_knowledge_seed()
    assert 20 <= len(points) <= 30
    grades = {grade for point in points for grade in point.grades}
    assert grades == {"初一", "初二", "初三", "中考综合"}
    assert all(point.common_mistakes for point in points)
    assert all(point.supported_question_types for point in points)


def test_seed_imports_all_knowledge_points(db_session) -> None:
    result = import_knowledge_seed(db_session)
    count = db_session.scalar(select(func.count()).select_from(KnowledgePoint))
    assert result.inserted == result.total
    assert result.updated == 0
    assert count == result.total


def test_repeated_seed_import_is_idempotent(db_session) -> None:
    first = import_knowledge_seed(db_session)
    second = import_knowledge_seed(db_session)
    count = db_session.scalar(select(func.count()).select_from(KnowledgePoint))
    assert second.inserted == 0
    assert second.updated == first.total
    assert count == first.total
