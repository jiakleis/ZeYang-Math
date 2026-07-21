from __future__ import annotations

import os
from pathlib import Path

from app.core.resources import ResourcePaths


def sqlite_url(path: Path) -> str:
    return f"sqlite:///{path.resolve().as_posix()}"


def initialize_app_database(
    database_path: Path,
    resources: ResourcePaths,
) -> None:
    """Upgrade and seed the writable AppData database from bundled resources."""
    resources.validate()
    database_path.parent.mkdir(parents=True, exist_ok=True)
    database_url = sqlite_url(database_path)
    os.environ["ZEYANG_DATABASE_URL"] = database_url

    from alembic import command
    from alembic.config import Config
    from sqlalchemy.orm import Session

    from app.core.config import get_settings

    get_settings.cache_clear()
    alembic_config = Config(str(resources.alembic_ini))
    alembic_config.set_main_option("script_location", str(resources.alembic_scripts))
    alembic_config.set_main_option("sqlalchemy.url", database_url)
    command.upgrade(alembic_config, "head")

    from app.database.seed import import_knowledge_seed, import_question_seed
    from app.database.session import create_engine_for_url

    engine = create_engine_for_url(database_url)
    try:
        with Session(engine) as session:
            import_knowledge_seed(session, resources.knowledge_seed)
            import_question_seed(session, resources.question_seed)
    finally:
        engine.dispose()
