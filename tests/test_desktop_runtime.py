from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
from urllib.request import urlopen

from sqlalchemy import create_engine, inspect

from app.core.resources import ResourcePaths
from desktop.config import LauncherConfig
from desktop.database import sqlite_url
from desktop.launcher import DesktopLauncher
from desktop.paths import AppPaths


def read_json(url: str) -> dict:
    with urlopen(url, timeout=3) as response:  # noqa: S310
        return json.loads(response.read().decode("utf-8"))


def test_launcher_uses_appdata_database_and_serves_learning_api(tmp_path: Path) -> None:
    paths = AppPaths.discover(tmp_path / "LocalAppData")
    launcher = DesktopLauncher(
        paths=paths,
        resources=ResourcePaths.discover(),
        config=LauncherConfig(
            health_timeout_seconds=10,
            health_poll_interval_seconds=0.05,
        ),
    )

    try:
        result = launcher.start()
        health = read_json(f"{result.base_url}/api/v1/health")
        first_request_paths = (
            "/api/v1/students/current",
            "/api/v1/learning-data/overview",
            "/api/v1/mastery",
        )
        with ThreadPoolExecutor(max_workers=len(first_request_paths)) as executor:
            first_responses = list(executor.map(
                lambda path: read_json(f"{result.base_url}{path}"),
                first_request_paths,
            ))
        student, learning, mastery = first_responses
        knowledge = read_json(f"{result.base_url}/api/v1/knowledge-points")
        with urlopen(f"{result.base_url}/", timeout=3) as response:  # noqa: S310
            home = response.read().decode("utf-8")
            home_content_type = response.headers["content-type"]
        with urlopen(f"{result.base_url}/practice", timeout=3) as response:  # noqa: S310
            practice_page = response.read().decode("utf-8")

        assert health["data"]["status"] == "ok"
        assert student["success"] is True
        assert knowledge["data"]["total"] > 0
        assert learning["success"] is True
        assert mastery["success"] is True
        assert "text/html" in home_content_type
        assert "泽洋初中数学学习系统" in home
        assert "智能练习" in practice_page
        assert paths.database.exists()
        assert Path(__file__).resolve().parents[1] not in paths.database.parents

        engine = create_engine(sqlite_url(paths.database))
        try:
            tables = set(inspect(engine).get_table_names())
            assert "students" in tables
            assert "questions" in tables
            assert "alembic_version" in tables
            with engine.connect() as connection:
                assert connection.exec_driver_sql(
                    "SELECT COUNT(*) FROM students"
                ).scalar_one() == 1
        finally:
            engine.dispose()
    finally:
        launcher.stop()
