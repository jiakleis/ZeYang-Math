import json
from pathlib import Path
import socket
import sys

import pytest

from desktop.config import LauncherConfig
from desktop.launcher import (
    AlreadyRunningError,
    DesktopLauncher,
    InstanceLock,
    LauncherStartupError,
    create_launcher_logger,
    redact_sensitive,
)
from desktop.paths import AppPaths
from desktop.process import find_available_port
from app.core.resources import ResourcePaths


class FakeBackend:
    def __init__(self) -> None:
        self.started = False
        self.stopped = False

    def start_backend(self) -> None:
        self.started = True

    def stop_backend(self) -> None:
        self.stopped = True


def paths_for(tmp_path: Path) -> AppPaths:
    return AppPaths.discover(tmp_path / "LocalAppData")


def no_database_init(*_args) -> None:
    return None


def resources_for(tmp_path: Path) -> ResourcePaths:
    root = tmp_path / "bundle"
    (root / "dist" / "server" / "prerendered-routes").mkdir(parents=True)
    (root / "dist" / "server" / "prerendered-routes" / "index.html").write_text(
        "<!doctype html>", encoding="utf-8"
    )
    (root / "dist" / "client" / "assets").mkdir(parents=True)
    return ResourcePaths.discover(root)


def test_appdata_paths_are_dynamic_and_outside_source(tmp_path: Path) -> None:
    paths = paths_for(tmp_path)
    paths.ensure()

    assert paths.root == (tmp_path / "LocalAppData" / "ZeyangMath").resolve()
    assert {item.name for item in paths.root.iterdir()} == {
        "data", "config", "logs", "backups", "runtime"
    }
    assert Path(__file__).resolve().parents[1] not in paths.root.parents


def test_dynamic_port_is_available() -> None:
    port = find_available_port()

    assert 0 < port < 65536
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as listener:
        listener.bind(("127.0.0.1", port))


def test_lock_prevents_second_instance(tmp_path: Path) -> None:
    lock_path = paths_for(tmp_path).lock_file
    first = InstanceLock(lock_path)
    second = InstanceLock(lock_path)

    assert first.acquire() is True
    assert second.acquire() is False
    first.release()
    assert second.acquire() is True
    second.release()


def test_launcher_writes_port_and_stops_cleanly(tmp_path: Path) -> None:
    fake = FakeBackend()
    paths = paths_for(tmp_path)
    launcher = DesktopLauncher(
        paths=paths,
        resources=resources_for(tmp_path),
        backend_factory=lambda *_args: fake,
        health_waiter=lambda *_args: True,
        database_initializer=no_database_init,
    )

    result = launcher.start()

    assert fake.started is True
    assert json.loads(paths.port_file.read_text(encoding="utf-8")) == {
        "port": result.port
    }
    launcher.stop()
    assert fake.stopped is True
    assert paths.port_file.exists() is False


def test_window_close_stops_backend_and_releases_lock(tmp_path: Path) -> None:
    fake = FakeBackend()
    paths = paths_for(tmp_path)
    opened_urls: list[str] = []
    launcher = DesktopLauncher(
        paths=paths,
        resources=resources_for(tmp_path),
        backend_factory=lambda *_args: fake,
        health_waiter=lambda *_args: True,
        database_initializer=no_database_init,
        webview_runner=opened_urls.append,
    )

    launcher.run()

    assert len(opened_urls) == 1
    assert opened_urls[0].startswith("http://127.0.0.1:")
    assert fake.stopped is True
    assert paths.port_file.exists() is False
    probe = InstanceLock(paths.lock_file)
    assert probe.acquire() is True
    probe.release()


def test_window_error_still_cleans_backend_and_lock(tmp_path: Path) -> None:
    fake = FakeBackend()
    paths = paths_for(tmp_path)

    def fail_window(_url: str) -> None:
        raise RuntimeError("window failed")

    launcher = DesktopLauncher(
        paths=paths,
        resources=resources_for(tmp_path),
        backend_factory=lambda *_args: fake,
        health_waiter=lambda *_args: True,
        database_initializer=no_database_init,
        webview_runner=fail_window,
    )

    with pytest.raises(RuntimeError, match="window failed"):
        launcher.run()

    assert fake.stopped is True
    assert paths.port_file.exists() is False
    probe = InstanceLock(paths.lock_file)
    assert probe.acquire() is True
    probe.release()


def test_health_failure_stops_backend_and_releases_lock(tmp_path: Path) -> None:
    fake = FakeBackend()
    paths = paths_for(tmp_path)
    launcher = DesktopLauncher(
        paths=paths,
        resources=resources_for(tmp_path),
        config=LauncherConfig(health_timeout_seconds=0.01),
        backend_factory=lambda *_args: fake,
        health_waiter=lambda *_args: False,
        database_initializer=no_database_init,
    )

    with pytest.raises(LauncherStartupError):
        launcher.start()

    assert fake.started is True
    assert fake.stopped is True
    assert paths.port_file.exists() is False
    probe = InstanceLock(paths.lock_file)
    assert probe.acquire() is True
    probe.release()


def test_second_launcher_returns_friendly_error(tmp_path: Path) -> None:
    paths = paths_for(tmp_path)
    held = InstanceLock(paths.lock_file)
    assert held.acquire() is True
    launcher = DesktopLauncher(
        paths=paths,
        resources=resources_for(tmp_path),
        database_initializer=no_database_init,
    )

    with pytest.raises(AlreadyRunningError, match="已经在运行"):
        launcher.start()
    held.release()


def test_launcher_log_and_redaction_contain_no_sensitive_value(tmp_path: Path) -> None:
    paths = paths_for(tmp_path)
    paths.ensure()
    logger = create_launcher_logger(paths.launcher_log)
    secret = "desktop-test-secret"
    logger.info("%s", redact_sensitive(f"Authorization=Bearer-{secret}"))
    for handler in logger.handlers:
        handler.flush()

    content = paths.launcher_log.read_text(encoding="utf-8")
    assert secret not in content
    assert "[REDACTED]" in content


def test_resource_paths_support_source_and_bundle_layout(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    source = ResourcePaths.discover()
    bundle_root = tmp_path / "bundle"
    monkeypatch.setattr(sys, "_MEIPASS", str(bundle_root), raising=False)
    bundle = ResourcePaths.discover()

    assert source.alembic_ini.name == "alembic.ini"
    assert source.knowledge_seed.name == "knowledge_points.v1.json"
    assert bundle.alembic_scripts == (bundle_root / "backend" / "alembic").resolve()
    assert bundle.question_seed == (
        bundle_root / "database" / "seeds" / "questions" / "questions.v1.json"
    ).resolve()
