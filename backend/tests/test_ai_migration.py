from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect
from app.core.config import get_settings


def test_ai_migration_upgrades_and_downgrades(tmp_path, monkeypatch) -> None:
    backend_root = Path(__file__).resolve().parents[1]
    database_path = tmp_path / "migration.db"
    database_url = f"sqlite:///{database_path.as_posix()}"
    monkeypatch.setenv("ZEYANG_DATABASE_URL", database_url)
    get_settings.cache_clear()
    config = Config(str(backend_root / "alembic.ini"))
    config.set_main_option("script_location", str(backend_root / "alembic"))
    config.set_main_option("sqlalchemy.url", database_url)
    command.upgrade(config, "head")
    engine = create_engine(f"sqlite:///{database_path.as_posix()}")
    assert {"ai_generation_batches", "ai_logs", "ai_candidate_questions"}.issubset(inspect(engine).get_table_names())
    engine.dispose()
    command.downgrade(config, "7b9c2f41a6d0")
    engine = create_engine(f"sqlite:///{database_path.as_posix()}")
    assert "ai_candidate_questions" not in inspect(engine).get_table_names()
    assert {"ai_generation_batches", "ai_logs"}.issubset(inspect(engine).get_table_names())
    engine.dispose()
    command.downgrade(config, "425306e600c6")
    engine = create_engine(f"sqlite:///{database_path.as_posix()}")
    assert "ai_generation_batches" not in inspect(engine).get_table_names()
    assert "ai_logs" not in inspect(engine).get_table_names()
    engine.dispose()
    get_settings.cache_clear()
