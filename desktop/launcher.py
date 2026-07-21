from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import json
import logging
from pathlib import Path
import re
from typing import Callable, Protocol

from app.core.resources import ResourcePaths

from .config import LauncherConfig
from .database import initialize_app_database
from .health import wait_for_health
from .paths import AppPaths
from .process import BackendProcess, find_available_port
from .webview import run_webview


class LauncherStartupError(RuntimeError):
    pass


class AlreadyRunningError(LauncherStartupError):
    pass


class BackendController(Protocol):
    def start_backend(self) -> None: ...
    def stop_backend(self) -> None: ...


class InstanceLock:
    def __init__(self, path: Path) -> None:
        self.path = path
        self._handle = None

    def acquire(self) -> bool:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        handle = self.path.open("a+b")
        if handle.tell() == 0:
            handle.write(b"0")
            handle.flush()
        handle.seek(0)
        try:
            if __import__("os").name == "nt":
                import msvcrt
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            handle.close()
            return False
        self._handle = handle
        return True

    def release(self) -> None:
        if self._handle is None:
            return
        self._handle.seek(0)
        try:
            if __import__("os").name == "nt":
                import msvcrt
                msvcrt.locking(self._handle.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                import fcntl
                fcntl.flock(self._handle.fileno(), fcntl.LOCK_UN)
        finally:
            self._handle.close()
            self._handle = None


_SENSITIVE = re.compile(
    r"(?i)(authorization|api[_-]?key|token|password)\s*[:=]\s*[^\s,;]+"
)


def redact_sensitive(message: str) -> str:
    return _SENSITIVE.sub(r"\1=[REDACTED]", message)


def create_launcher_logger(path: Path) -> logging.Logger:
    logger = logging.getLogger(f"zeyang.desktop.{path}")
    logger.setLevel(logging.INFO)
    logger.disabled = False
    logger.propagate = False
    if not logger.handlers:
        handler = logging.FileHandler(path, encoding="utf-8")
        handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
        logger.addHandler(handler)
    return logger


@dataclass(frozen=True, slots=True)
class LaunchResult:
    host: str
    port: int
    base_url: str


BackendFactory = Callable[[str, int, Path, str], BackendController]
HealthWaiter = Callable[[str, int, float, float], bool]
DatabaseInitializer = Callable[[Path, ResourcePaths], None]
WebViewRunner = Callable[[str], None]


def _default_backend_factory(
    host: str,
    port: int,
    database_path: Path,
    application_mode: str,
) -> BackendController:
    return BackendProcess(
        host=host,
        port=port,
        database_path=database_path,
        application_mode=application_mode,
    )


def _default_health_waiter(host: str, port: int, timeout: float, poll: float) -> bool:
    return wait_for_health(
        host,
        port,
        timeout_seconds=timeout,
        poll_interval_seconds=poll,
    )


class DesktopLauncher:
    def __init__(
        self,
        *,
        paths: AppPaths | None = None,
        config: LauncherConfig | None = None,
        resources: ResourcePaths | None = None,
        backend_factory: BackendFactory = _default_backend_factory,
        health_waiter: HealthWaiter = _default_health_waiter,
        database_initializer: DatabaseInitializer = initialize_app_database,
        webview_runner: WebViewRunner = run_webview,
    ) -> None:
        self.paths = paths or AppPaths.discover()
        self.config = config or LauncherConfig()
        self.resources = resources or ResourcePaths.discover()
        self.backend_factory = backend_factory
        self.health_waiter = health_waiter
        self.database_initializer = database_initializer
        self.webview_runner = webview_runner
        self._lock = InstanceLock(self.paths.lock_file)
        self._backend: BackendController | None = None
        self._logger: logging.Logger | None = None

    def start(self) -> LaunchResult:
        self.paths.ensure()
        self._logger = create_launcher_logger(self.paths.launcher_log)
        if not self._lock.acquire():
            raise AlreadyRunningError("泽洋数学学习系统已经在运行")

        try:
            self._logger.info("launcher start time=%s", datetime.now(timezone.utc).isoformat())
            self.resources.validate_frontend()
            self._logger.info("database preparing")
            self.database_initializer(self.paths.database, self.resources)
            # Alembic's logging configuration may disable loggers that existed
            # before migrations ran. Restore the desktop file logger afterward.
            self._logger = create_launcher_logger(self.paths.launcher_log)
            port = find_available_port(self.config.host)
            self._backend = self.backend_factory(
                self.config.host,
                port,
                self.paths.database,
                self.config.application_mode,
            )
            self._logger.info("backend starting host=%s port=%s", self.config.host, port)
            self._backend.start_backend()
            self.paths.port_file.write_text(
                json.dumps({"port": port}, ensure_ascii=False),
                encoding="utf-8",
            )
            healthy = self.health_waiter(
                self.config.host,
                port,
                self.config.health_timeout_seconds,
                self.config.health_poll_interval_seconds,
            )
            if not healthy:
                raise LauncherStartupError("后台服务启动失败，请查看启动日志")
            self._logger.info("backend healthy port=%s", port)
            return LaunchResult(
                host=self.config.host,
                port=port,
                base_url=f"http://{self.config.host}:{port}",
            )
        except Exception:
            self.stop()
            raise

    def stop(self) -> None:
        if self._backend is not None:
            self._backend.stop_backend()
            self._backend = None
        if self.paths.port_file.exists():
            self.paths.port_file.unlink()
        if self._logger is not None:
            self._logger.info("launcher stopped")
        self._lock.release()

    def run(self) -> LaunchResult:
        """Run the backend and block in the desktop window until it closes."""
        try:
            result = self.start()
            self.webview_runner(result.base_url)
            return result
        finally:
            self.stop()


def main() -> int:
    import sys

    application_mode = "self_use" if "--admin" in sys.argv else "student"
    config = LauncherConfig(application_mode=application_mode)
    launcher = DesktopLauncher(config=config)
    try:
        launcher.run()
    except AlreadyRunningError as error:
        print(str(error))
        return 2
    except KeyboardInterrupt:
        return 0
    except LauncherStartupError as error:
        print(str(error))
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
