from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Barrier
from unittest.mock import Mock

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from app.database.base import Base
from app.database.session import create_engine_for_url
from app.models import Student
from app.services.student_service import CURRENT_STUDENT_ID, StudentService


def test_unique_constraint_race_rolls_back_and_returns_existing_student() -> None:
    existing = Student(
        id=CURRENT_STUDENT_ID,
        nickname="泽洋同学",
        grade="初二",
        learning_target="巩固初中数学基础",
        daily_question_goal=10,
        streak_days=0,
    )
    session = Mock(spec=Session)
    service = StudentService(session)
    service.repository = Mock()
    service.repository.get.side_effect = [None, existing]
    service.repository.create.side_effect = IntegrityError(
        "unique student",
        params=None,
        orig=RuntimeError("unique constraint"),
    )

    student = service.get_current()

    assert student is existing
    session.rollback.assert_called_once_with()
    assert service.repository.get.call_count == 2


def test_concurrent_default_student_requests_return_one_student(
    tmp_path: Path,
) -> None:
    engine = create_engine_for_url(
        f"sqlite:///{(tmp_path / 'student-concurrency.db').as_posix()}"
    )
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, class_=Session, expire_on_commit=False)
    start = Barrier(8)

    def get_current_student() -> str:
        start.wait(timeout=5)
        with factory() as session:
            return StudentService(session).get_current().id

    try:
        with ThreadPoolExecutor(max_workers=8) as executor:
            ids = list(executor.map(lambda _index: get_current_student(), range(8)))

        with factory() as session:
            student_count = session.scalar(select(func.count()).select_from(Student))
        assert ids == [CURRENT_STUDENT_ID] * 8
        assert student_count == 1
    finally:
        Base.metadata.drop_all(engine)
        engine.dispose()
