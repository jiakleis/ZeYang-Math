from __future__ import annotations

from dataclasses import dataclass, replace
from enum import StrEnum
from threading import RLock

from app.ai.errors import AIConfigurationError, AINetworkDisabledError
from app.ai.interfaces import AIProvider
from app.ai.providers.deepseek_models import DeepSeekHttpTransport
from app.ai.providers.factory import get_ai_provider
from app.core.config import Settings


class ApplicationMode(StrEnum):
    STUDENT = "student"
    SELF_USE = "self_use"


@dataclass(frozen=True, slots=True)
class AIAppConfig:
    """Non-sensitive application AI preferences; credentials never belong here."""

    application_mode: ApplicationMode = ApplicationMode.STUDENT
    ai_enabled: bool = False
    network_enabled: bool = False
    provider: str = "fake"
    model: str = "fake-question-model"


class AppConfigStore:
    """Thread-safe in-memory store for non-sensitive application settings."""

    def __init__(self, initial: AIAppConfig | None = None) -> None:
        self._config = initial or AIAppConfig()
        self._lock = RLock()

    def load(self) -> AIAppConfig:
        with self._lock:
            return self._config

    def save(self, config: AIAppConfig) -> None:
        if not isinstance(config, AIAppConfig):
            raise TypeError("config must be an AIAppConfig")
        with self._lock:
            self._config = config


@dataclass(frozen=True, slots=True)
class EffectiveAISettings:
    application_mode: ApplicationMode
    ai_enabled: bool
    network_enabled: bool
    provider: str
    model: str

    @classmethod
    def from_config(cls, config: AIAppConfig) -> EffectiveAISettings:
        return cls(
            application_mode=config.application_mode,
            ai_enabled=config.ai_enabled,
            network_enabled=config.network_enabled,
            provider=config.provider,
            model=config.model,
        )

    @property
    def real_provider_allowed(self) -> bool:
        return (
            self.application_mode is ApplicationMode.SELF_USE
            and self.ai_enabled
            and self.network_enabled
            and self.provider != "fake"
        )

    def apply_to(self, base: Settings) -> Settings:
        return replace(
            base,
            ai_enabled=self.ai_enabled,
            ai_network_enabled=self.network_enabled,
            ai_provider=self.provider,
            ai_model=self.model,
        )


class AIConfigurationService:
    def __init__(self, store: AppConfigStore, base_settings: Settings) -> None:
        self._store = store
        self._base_settings = base_settings

    def get_effective_settings(self) -> EffectiveAISettings:
        return EffectiveAISettings.from_config(self._store.load())

    def update(self, config: AIAppConfig) -> EffectiveAISettings:
        self._store.save(config)
        return self.get_effective_settings()

    def create_provider(
        self,
        *,
        fake_mode: str = "success",
        http_client: DeepSeekHttpTransport | None = None,
    ) -> AIProvider:
        effective = self.get_effective_settings()
        if effective.provider != "fake":
            if effective.application_mode is not ApplicationMode.SELF_USE:
                raise AIConfigurationError("Self-use mode is required")
            if not effective.ai_enabled:
                raise AIConfigurationError("AI service is disabled")
            if not effective.network_enabled:
                raise AINetworkDisabledError("AI network access is disabled")
        return get_ai_provider(
            effective.apply_to(self._base_settings),
            fake_mode=fake_mode,
            http_client=http_client,
        )
