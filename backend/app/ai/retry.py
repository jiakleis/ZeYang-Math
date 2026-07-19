import asyncio
from collections.abc import Awaitable, Callable
from time import perf_counter
from typing import TypeVar

from app.ai.errors import AIError, AIOutputSchemaInvalidError, AIProviderError, AIProviderTimeoutError
from app.ai.results import ProviderResponse

from .usage import AIProviderAttempt


T = TypeVar("T", bound=ProviderResponse)
SleepFunction = Callable[[float], Awaitable[None]]
AttemptCallback = Callable[[AIProviderAttempt], None]


class AIRetryPolicy:
    def __init__(
        self,
        max_retries: int = 2,
        *,
        base_delay_seconds: float = 0.5,
        sleep_func: SleepFunction = asyncio.sleep,
    ) -> None:
        if max_retries < 0 or base_delay_seconds < 0:
            raise ValueError("Retry policy values cannot be negative")
        self.max_retries = max_retries
        self.base_delay_seconds = base_delay_seconds
        self.sleep_func = sleep_func

    async def execute(
        self,
        operation: Callable[[], Awaitable[T]],
        *,
        on_attempt: AttemptCallback | None = None,
    ) -> T:
        for attempt_number in range(1, self.max_retries + 2):
            started = perf_counter()
            try:
                result = await operation()
                usage = result.usage
                if usage.input_tokens < 0 or usage.output_tokens < 0 or usage.total_tokens < 0:
                    raise AIOutputSchemaInvalidError("Provider token usage is invalid")
                self._notify(on_attempt, AIProviderAttempt(
                    attempt=attempt_number,
                    status="succeeded",
                    latency_ms=self._latency_ms(started),
                    input_tokens=usage.input_tokens,
                    output_tokens=usage.output_tokens,
                    total_tokens=usage.total_tokens,
                    provider_request_id=result.request_id,
                ))
                return result
            except AIError as error:
                self._notify(on_attempt, AIProviderAttempt(
                    attempt=attempt_number,
                    status="timeout" if isinstance(error, AIProviderTimeoutError) else "failed",
                    latency_ms=self._latency_ms(started),
                    error_code=error.code,
                ))
                if not self._should_retry(error) or attempt_number > self.max_retries:
                    raise
            except Exception as error:
                mapped = AIProviderError("AI provider request failed")
                self._notify(on_attempt, AIProviderAttempt(
                    attempt=attempt_number,
                    status="failed",
                    latency_ms=self._latency_ms(started),
                    error_code=mapped.code,
                ))
                if attempt_number > self.max_retries:
                    raise mapped from error
            await self.sleep_func(self.base_delay_seconds * (2 ** (attempt_number - 1)))
        raise RuntimeError("unreachable retry state")

    @staticmethod
    def _should_retry(error: AIError) -> bool:
        return isinstance(error, AIProviderError) and error.retryable

    @staticmethod
    def _notify(callback: AttemptCallback | None, attempt: AIProviderAttempt) -> None:
        if callback is not None:
            callback(attempt)

    @staticmethod
    def _latency_ms(started: float) -> int:
        return max(0, round((perf_counter() - started) * 1000))
