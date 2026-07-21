from dataclasses import dataclass, field
from functools import lru_cache
import os
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[2]
PROJECT_ROOT = BACKEND_ROOT.parent
DEFAULT_DATABASE_PATH = PROJECT_ROOT / "database" / "local" / "zeyang_math.db"
DEFAULT_DATABASE_URL = f"sqlite:///{DEFAULT_DATABASE_PATH.as_posix()}"


@dataclass(frozen=True, slots=True)
class Settings:
    app_name: str = "泽洋初中数学学习系统 API"
    api_v1_prefix: str = "/api/v1"
    database_url: str = DEFAULT_DATABASE_URL
    debug: bool = False
    application_mode: str = "student"
    ai_enabled: bool = False
    ai_provider: str = "fake"
    ai_model: str = "fake-question-model"
    ai_timeout_seconds: int = 30
    ai_max_retries: int = 2
    ai_max_output_tokens: int = 4096
    ai_log_payloads: bool = False
    deepseek_api_key: str = field(default="", repr=False)
    deepseek_base_url: str = ""
    ai_network_enabled: bool = False
    real_ai_test: bool = False
    cors_origins: tuple[str, ...] = (
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:3001",
        "http://127.0.0.1:3001",
    )


@lru_cache
def get_settings() -> Settings:
    timeout = int(os.getenv("AI_TIMEOUT_SECONDS", "30"))
    retries = int(os.getenv("AI_MAX_RETRIES", "2"))
    max_output_tokens = int(os.getenv("AI_MAX_OUTPUT_TOKENS", "4096"))
    if timeout <= 0:
        raise ValueError("AI_TIMEOUT_SECONDS must be greater than zero")
    if retries < 0:
        raise ValueError("AI_MAX_RETRIES cannot be negative")
    if max_output_tokens <= 0:
        raise ValueError("AI_MAX_OUTPUT_TOKENS must be greater than zero")
    return Settings(
        database_url=os.getenv("ZEYANG_DATABASE_URL", DEFAULT_DATABASE_URL),
        debug=os.getenv("ZEYANG_DEBUG", "false").lower() == "true",
        application_mode=os.getenv("APPLICATION_MODE", "student"),
        ai_enabled=os.getenv("AI_ENABLED", "false").lower() == "true",
        ai_provider=os.getenv("AI_PROVIDER", "fake"),
        ai_model=os.getenv("AI_MODEL", "fake-question-model"),
        ai_timeout_seconds=timeout,
        ai_max_retries=retries,
        ai_max_output_tokens=max_output_tokens,
        ai_log_payloads=os.getenv("AI_LOG_PAYLOADS", "false").lower() == "true",
        deepseek_api_key=os.getenv("DEEPSEEK_API_KEY", ""),
        deepseek_base_url=os.getenv("DEEPSEEK_BASE_URL", ""),
        ai_network_enabled=os.getenv("AI_NETWORK_ENABLED", "false").lower() == "true",
        real_ai_test=os.getenv("REAL_AI_TEST", "false").lower() == "true",
        cors_origins=tuple(origin.strip() for origin in os.getenv(
            "ZEYANG_CORS_ORIGINS",
            "http://localhost:3000,http://127.0.0.1:3000,http://localhost:3001,http://127.0.0.1:3001",
        ).split(",") if origin.strip()),
    )
