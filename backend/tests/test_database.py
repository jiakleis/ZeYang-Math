from sqlalchemy import inspect, text

from app.database.base import Base
from app.database.session import create_engine_for_url
import app.models  # noqa: F401


def test_sqlite_connection(tmp_path) -> None:
    engine = create_engine_for_url(f"sqlite:///{(tmp_path / 'connection.db').as_posix()}")
    with engine.connect() as connection:
        assert connection.scalar(text("SELECT 1")) == 1
        assert connection.scalar(text("PRAGMA foreign_keys")) == 1
    engine.dispose()


def test_all_core_model_tables_can_be_created(tmp_path) -> None:
    engine = create_engine_for_url(f"sqlite:///{(tmp_path / 'models.db').as_posix()}")
    Base.metadata.create_all(engine)
    assert set(inspect(engine).get_table_names()) == {
        "students",
        "knowledge_points",
        "questions",
        "practice_sessions",
        "practice_questions",
        "answer_records",
        "error_book",
        "mastery_records",
        "ai_generation_batches",
        "ai_logs",
        "ai_candidate_questions",
    }
    engine.dispose()
