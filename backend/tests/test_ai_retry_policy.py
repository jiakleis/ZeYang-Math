import pytest

from app.ai.errors import (
    AIConfigurationError,
    AIOutputSchemaInvalidError,
    AIProviderError,
    AIProviderRateLimitError,
    AIProviderTimeoutError,
)
from app.ai.results import ProviderResponse, ProviderUsage
from app.ai.retry import AIRetryPolicy


def response() -> ProviderResponse:
    return ProviderResponse(data={}, provider="fake", model="test")


@pytest.mark.anyio
async def test_success_uses_attempt_one_without_sleep() -> None:
    calls = 0
    sleeps: list[float] = []
    attempts = []

    async def operation() -> ProviderResponse:
        nonlocal calls
        calls += 1
        return response()

    async def fake_sleep(delay: float) -> None:
        sleeps.append(delay)

    result = await AIRetryPolicy(sleep_func=fake_sleep).execute(operation, on_attempt=attempts.append)
    assert result == response()
    assert calls == 1
    assert sleeps == []
    assert [item.attempt for item in attempts] == [1]


@pytest.mark.anyio
@pytest.mark.parametrize("retry_error", [
    AIProviderTimeoutError("timeout"),
    AIProviderRateLimitError("rate limited"),
    AIProviderError("server failed"),
])
async def test_retryable_error_retries_then_succeeds(retry_error: Exception) -> None:
    calls = 0
    sleeps: list[float] = []
    attempts = []

    async def operation() -> ProviderResponse:
        nonlocal calls
        calls += 1
        if calls < 3:
            raise retry_error
        return response()

    async def fake_sleep(delay: float) -> None:
        sleeps.append(delay)

    await AIRetryPolicy(max_retries=2, sleep_func=fake_sleep).execute(operation, on_attempt=attempts.append)
    assert calls == 3
    assert sleeps == [0.5, 1.0]
    assert [item.attempt for item in attempts] == [1, 2, 3]
    assert attempts[-1].status == "succeeded"


@pytest.mark.anyio
@pytest.mark.parametrize("error", [
    AIConfigurationError("bad credentials"),
    AIOutputSchemaInvalidError("bad schema"),
])
async def test_non_retryable_error_stops_after_first_attempt(error: Exception) -> None:
    calls = 0
    sleeps: list[float] = []

    async def operation() -> ProviderResponse:
        nonlocal calls
        calls += 1
        raise error

    async def fake_sleep(delay: float) -> None:
        sleeps.append(delay)

    with pytest.raises(type(error)):
        await AIRetryPolicy(sleep_func=fake_sleep).execute(operation)
    assert calls == 1
    assert sleeps == []


@pytest.mark.anyio
async def test_non_retryable_provider_error_stops_after_first_attempt() -> None:
    calls = 0

    async def operation() -> ProviderResponse:
        nonlocal calls
        calls += 1
        raise AIProviderError("bad request", retryable=False)

    with pytest.raises(AIProviderError):
        await AIRetryPolicy(sleep_func=lambda _delay: _completed()).execute(operation)
    assert calls == 1


@pytest.mark.anyio
async def test_negative_token_usage_is_rejected_without_retry() -> None:
    calls = 0

    async def operation() -> ProviderResponse:
        nonlocal calls
        calls += 1
        return ProviderResponse(
            data={}, provider="fake", model="test", usage=ProviderUsage(input_tokens=-1),
        )

    with pytest.raises(AIOutputSchemaInvalidError):
        await AIRetryPolicy(sleep_func=lambda _delay: _completed()).execute(operation)
    assert calls == 1


async def _completed() -> None:
    return None
