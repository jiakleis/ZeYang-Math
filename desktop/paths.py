from __future__ import annotations

from dataclasses import dataclass
import os
from pathlib import Path


@dataclass(frozen=True, slots=True)
class AppPaths:
    root: Path
    data: Path
    config: Path
    logs: Path
    backups: Path
    runtime: Path

    @classmethod
    def discover(cls, local_app_data: Path | None = None) -> "AppPaths":
        if local_app_data is None:
            configured = os.environ.get("LOCALAPPDATA")
            local_app_data = (
                Path(configured)
                if configured
                else Path.home() / "AppData" / "Local"
            )
        root = local_app_data.expanduser().resolve() / "ZeyangMath"
        return cls(
            root=root,
            data=root / "data",
            config=root / "config",
            logs=root / "logs",
            backups=root / "backups",
            runtime=root / "runtime",
        )

    @property
    def database(self) -> Path:
        return self.data / "learning.db"

    @property
    def lock_file(self) -> Path:
        return self.runtime / "app.lock"

    @property
    def port_file(self) -> Path:
        return self.runtime / "port.json"

    @property
    def launcher_log(self) -> Path:
        return self.logs / "launcher.log"

    def ensure(self) -> None:
        for path in (
            self.data,
            self.config,
            self.logs,
            self.backups,
            self.runtime,
        ):
            path.mkdir(parents=True, exist_ok=True)
