from __future__ import annotations

from dataclasses import replace
from time import perf_counter

from app.ai.commands import ProviderRequest
from app.ai.configuration import (
    AIAppConfig,
    AIConfigurationService,
    ApplicationMode,
    EffectiveAISettings,
)
from app.ai.credentials import CredentialStore
from app.ai.errors import (
    AIConfigurationError,
    AICredentialNotConfiguredError,
    AINetworkDisabledError,
    CredentialStoreUnavailableError,
)
from app.ai.providers.deepseek_models import DeepSeekHttpTransport
from app.ai.providers.factory import get_ai_provider
from app.ai.providers.http_client import DeepSeekHttpClient
from app.ai.schemas.config_api import UpdateAIConfigRequest
from app.core.config import Settings


class AIConfigurationAPIService:
    """Coordinate local configuration and credentials without persisting secrets."""

    def __init__(
        self,
        configuration: AIConfigurationService,
        credentials: CredentialStore,
        base_settings: Settings,
        *,
        http_client: DeepSeekHttpTransport | None = None,
    ) -> None:
        self._configuration = configuration
        self._credentials = credentials
        self._base_settings = base_settings
        self._http_client = http_client

    def status(self) -> tuple[EffectiveAISettings, bool, bool]:
        effective = self._configuration.get_effective_settings()
        try:
            has_stored_credential = self._credentials.has_key()
        except CredentialStoreUnavailableError:
            has_stored_credential = False
        has_credential = has_stored_credential or bool(
            self._base_settings.deepseek_api_key
        )
        ready = (
            effective.application_mode is ApplicationMode.SELF_USE
            and effective.ai_enabled
            and (
                effective.provider == "fake"
                or (effective.network_enabled and has_credential)
            )
        )
        return effective, has_credential, ready

    def update(self, request: UpdateAIConfigRequest) -> tuple[EffectiveAISettings, bool, bool]:
        self._require_self_use()
        current = self._configuration.get_effective_settings()
        config = AIAppConfig(
            application_mode=current.application_mode,
            ai_enabled=request.ai_enabled if request.ai_enabled is not None else current.ai_enabled,
            network_enabled=(
                request.network_enabled
                if request.network_enabled is not None
                else current.network_enabled
            ),
            provider=request.provider if request.provider is not None else current.provider,
            model=request.model.strip() if request.model is not None else current.model,
        )
        self._configuration.update(config)
        return self.status()

    def save_credential(self, key: str) -> bool:
        self._require_self_use()
        self._credentials.save_key(key)
        return self._credentials.has_key()

    def delete_credential(self) -> bool:
        self._require_self_use()
        self._credentials.delete_key()
        return self._credentials.has_key()

    async def test_connection(self) -> tuple[str, str, int]:
        effective = self._configuration.get_effective_settings()
        if effective.provider != "deepseek":
            raise AIConfigurationError("DeepSeek provider is not selected")
        provider = self.create_provider(http_client=self._http_client)
        started = perf_counter()
        response = await provider.generate_structured(ProviderRequest(
            operation="connectionTest",
            payload={
                "systemPrompt": "Return only a JSON object.",
                "userPrompt": 'Return exactly {"status":"ok"}.',
            },
            schema_version="connection-test.v1",
        ))
        latency = max(0, round((perf_counter() - started) * 1000))
        return response.provider, response.model, latency

    def create_provider(
        self,
        *,
        fake_mode: str = "success",
        http_client: DeepSeekHttpTransport | None = None,
    ):
        effective = self._configuration.get_effective_settings()
        if effective.provider == "fake":
            return get_ai_provider(
                effective.apply_to(self._base_settings),
                fake_mode=fake_mode,
                http_client=http_client,
            )

        self._require_self_use()
        if not effective.ai_enabled:
            raise AIConfigurationError("AI service is disabled")
        if not effective.network_enabled:
            raise AINetworkDisabledError("AI network access is disabled")

        try:
            stored_key = self._credentials.get_key()
        except CredentialStoreUnavailableError:
            stored_key = None
        key = stored_key or self._base_settings.deepseek_api_key
        if not key:
            raise AICredentialNotConfiguredError("AI credential is not configured")

        settings = effective.apply_to(replace(
            self._base_settings,
            deepseek_api_key=key,
            real_ai_test=True,
        ))
        transport = http_client or self._http_client
        if transport is None:
            transport = DeepSeekHttpClient(network_enabled=True)
        return get_ai_provider(
            settings,
            fake_mode=fake_mode,
            http_client=transport,
        )

    def _require_self_use(self) -> EffectiveAISettings:
        effective = self._configuration.get_effective_settings()
        if effective.application_mode is not ApplicationMode.SELF_USE:
            raise AIConfigurationError("Self-use mode is required")
        return effective
