from time import perf_counter
from uuid import uuid4

from sqlalchemy.orm import Session

from app.ai.errors import (
    AIError,
    AIProviderError,
    AIProviderRateLimitError,
    AIProviderTimeoutError,
)
from app.ai.interfaces import AIProvider
from app.ai.results import AIHealthResult
from app.core.config import Settings
from app.models import AILog


SAFE_ERROR_MESSAGES = {
    "AI_PROVIDER_TIMEOUT": "AI provider request timed out",
    "AI_PROVIDER_RATE_LIMIT": "AI provider rate limited",
    "AI_PROVIDER_ERROR": "AI provider request failed",
    "AI_CONFIGURATION_ERROR": "AI service configuration is invalid",
}


class AIService:
    def __init__(self, session: Session, settings: Settings, provider: AIProvider) -> None:
        self.session = session
        self.settings = settings
        self.provider = provider

    def status(self) -> AIHealthResult:
        return AIHealthResult(
            enabled=self.settings.ai_enabled,
            configured=self.settings.ai_provider == "fake",
            provider=self.settings.ai_provider,
            model=self.settings.ai_model,
            healthy=False,
            reason="disabled" if not self.settings.ai_enabled else "notChecked",
        )

    async def health_check(self) -> AIHealthResult:
        if not self.settings.ai_enabled:
            return self.status()

        trace_id = str(uuid4())
        started = perf_counter()
        try:
            result = await self.provider.health_check()
            latency_ms = max(0, round((perf_counter() - started) * 1000))
            self._write_log(
                trace_id=trace_id,
                status="succeeded",
                latency_ms=latency_ms,
            )
            return AIHealthResult(
                enabled=True,
                configured=True,
                provider=result.provider,
                model=result.model,
                healthy=result.healthy,
                latency_ms=latency_ms,
                reason=result.reason,
                trace_id=trace_id,
            )
        except AIError as error:
            latency_ms = max(0, round((perf_counter() - started) * 1000))
            status = "timeout" if isinstance(error, AIProviderTimeoutError) else "failed"
            self._write_log(
                trace_id=trace_id,
                status=status,
                latency_ms=latency_ms,
                error_code=error.code,
                error_message=SAFE_ERROR_MESSAGES.get(error.code, "AI service request failed"),
            )
            raise
        except Exception as error:
            latency_ms = max(0, round((perf_counter() - started) * 1000))
            mapped = AIProviderError("Unexpected provider error")
            self._write_log(
                trace_id=trace_id,
                status="failed",
                latency_ms=latency_ms,
                error_code=mapped.code,
                error_message=SAFE_ERROR_MESSAGES[mapped.code],
            )
            raise mapped from error

    def _write_log(
        self,
        *,
        trace_id: str,
        status: str,
        latency_ms: int,
        error_code: str | None = None,
        error_message: str | None = None,
    ) -> None:
        self.session.add(AILog(
            trace_id=trace_id,
            operation="healthCheck",
            provider=self.provider.name,
            model=self.provider.model,
            status=status,
            attempt=1,
            latency_ms=latency_ms,
            error_code=error_code,
            error_message=error_message,
        ))
        self.session.commit()
