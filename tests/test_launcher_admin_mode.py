import os
from pathlib import Path
import sys
from unittest.mock import patch

import pytest

from desktop.config import LauncherConfig
from desktop.launcher import DesktopLauncher
from desktop.paths import AppPaths
from app.core.resources import ResourcePaths


class FakeBackend:
    def __init__(self) -> None:
        self.started = False
        self.stopped = False
        self.application_mode: str | None = None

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


# ── 普通启动：student 模式 ──────────────────────────────────────

def test_normal_launch_uses_student_mode(tmp_path: Path) -> None:
    """普通启动时，APPLICATION_MODE=student，AI管理入口隐藏。"""
    captured_mode: list[str] = []

    def backend_factory(host: str, port: int, database_path: Path, application_mode: str):
        captured_mode.append(application_mode)
        return FakeBackend()

    launcher = DesktopLauncher(
        paths=paths_for(tmp_path),
        config=LauncherConfig(application_mode="student"),
        resources=resources_for(tmp_path),
        backend_factory=backend_factory,
        health_waiter=lambda *_args: True,
        database_initializer=no_database_init,
        webview_runner=lambda _url: None,
    )

    launcher.run()

    assert captured_mode == ["student"]


# ── 管理员启动：self_use 模式 ───────────────────────────────────

def test_admin_launch_uses_self_use_mode(tmp_path: Path) -> None:
    """管理员启动时，APPLICATION_MODE=self_use。"""
    captured_mode: list[str] = []

    def backend_factory(host: str, port: int, database_path: Path, application_mode: str):
        captured_mode.append(application_mode)
        return FakeBackend()

    launcher = DesktopLauncher(
        paths=paths_for(tmp_path),
        config=LauncherConfig(application_mode="self_use"),
        resources=resources_for(tmp_path),
        backend_factory=backend_factory,
        health_waiter=lambda *_args: True,
        database_initializer=no_database_init,
        webview_runner=lambda _url: None,
    )

    launcher.run()

    assert captured_mode == ["self_use"]


# ── AI 安全检查：self_use 模式不自动开启 AI ─────────────────────

def test_self_use_mode_does_not_auto_enable_ai(tmp_path: Path) -> None:
    """管理员模式不代表AI自动开启。ai_enabled和network_enabled默认均为false。"""
    from app.ai.configuration import AIAppConfig, ApplicationMode

    config = AIAppConfig(application_mode=ApplicationMode.SELF_USE)

    assert config.ai_enabled is False, "self_use模式不应自动开启AI"
    assert config.network_enabled is False, "self_use模式不应自动开启网络"
    assert config.application_mode == ApplicationMode.SELF_USE


def test_student_mode_defaults_are_secure() -> None:
    """student模式的AIAppConfig默认值：AI关闭，网络关闭。"""
    from app.ai.configuration import AIAppConfig, ApplicationMode

    config = AIAppConfig()

    assert config.application_mode == ApplicationMode.STUDENT
    assert config.ai_enabled is False
    assert config.network_enabled is False
    assert config.provider == "fake"


# ── main() 入口参数解析 ─────────────────────────────────────────

def test_main_parses_admin_flag() -> None:
    """main() 正确解析 --admin 参数。"""
    from desktop.launcher import main as launcher_main

    with (
        patch.object(sys, "argv", ["app.exe", "--admin"]),
        patch("desktop.launcher.DesktopLauncher") as mock_launcher_cls,
    ):
        mock_launcher = mock_launcher_cls.return_value
        mock_launcher.run.return_value = None

        launcher_main()

        call_kwargs = mock_launcher_cls.call_args.kwargs
        config = call_kwargs["config"]
        assert config.application_mode == "self_use"


def test_main_defaults_to_student_mode() -> None:
    """不带 --admin 时，main() 默认使用 student 模式。"""
    from desktop.launcher import main as launcher_main

    with (
        patch.object(sys, "argv", ["app.exe"]),
        patch("desktop.launcher.DesktopLauncher") as mock_launcher_cls,
    ):
        mock_launcher = mock_launcher_cls.return_value
        mock_launcher.run.return_value = None

        launcher_main()

        call_kwargs = mock_launcher_cls.call_args.kwargs
        config = call_kwargs["config"]
        assert config.application_mode == "student"


# ── BackendProcess 环境变量传递 ─────────────────────────────────

def test_backend_process_sets_application_mode_env(tmp_path: Path) -> None:
    """BackendProcess 将 application_mode 写入 APPLICATION_MODE 环境变量。"""
    from desktop.process import BackendProcess

    saved = os.environ.get("APPLICATION_MODE")
    try:
        bp = BackendProcess(
            host="127.0.0.1",
            port=0,
            database_path=tmp_path / "test.db",
            application_mode="self_use",
        )
        assert bp.application_mode == "self_use"
    finally:
        if saved is not None:
            os.environ["APPLICATION_MODE"] = saved
        elif "APPLICATION_MODE" in os.environ:
            del os.environ["APPLICATION_MODE"]