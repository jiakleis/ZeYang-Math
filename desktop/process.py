from __future__ import annotations

import os
from pathlib import Path
import socket
from threading import Thread
from typing import Any


def find_available_port(host: str = "127.0.0.1") -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as listener:
        listener.bind((host, 0))
        return int(listener.getsockname()[1])


class BackendProcess:
    """Run Uvicorn inside the launcher process without a shell subprocess."""

    def __init__(
        self,
        *,
        host: str,
        port: int,
        database_path: Path,
        application_mode: str = "student",
    ) -> None:
        self.host = host
        self.port = port
        self.database_path = database_path
        self.application_mode = application_mode
        self._server: Any | None = None
        self._thread: Thread | None = None

    def start_backend(self) -> None:
        if self._thread is not None and self._thread.is_alive():
            return
        import uvicorn

        os.environ["ZEYANG_DATABASE_URL"] = (
            f"sqlite:///{self.database_path.resolve().as_posix()}"
        )
        os.environ["APPLICATION_MODE"] = self.application_mode
        from app.core.config import get_settings

        get_settings.cache_clear()
        config = uvicorn.Config(
            "app.main:app",
            host=self.host,
            port=self.port,
            log_level="warning",
            access_log=False,
            # PyInstaller's windowed bootloader does not provide stdout/stderr.
            # Keep Uvicorn from configuring console-bound formatters; desktop
            # lifecycle events are written by the launcher file logger instead.
            log_config=None,
        )
        self._server = uvicorn.Server(config)
        self._thread = Thread(
            target=self._server.run,
            name="zeyang-fastapi",
            daemon=True,
        )
        self._thread.start()

    def stop_backend(self) -> None:
        if self._server is not None:
            self._server.should_exit = True
        if self._thread is not None and self._thread.is_alive():
            self._thread.join(timeout=5)
