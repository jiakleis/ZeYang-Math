from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class LauncherConfig:
    host: str = "127.0.0.1"
    health_timeout_seconds: float = 15.0
    health_poll_interval_seconds: float = 0.2
    application_mode: str = "student"
