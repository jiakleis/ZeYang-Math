import pytest

from app.ai.commands import ProviderRequest
from app.ai.errors import AIProviderError, AIProviderRateLimitError, AIProviderTimeoutError
from app.ai.providers import FakeProvider


@pytest.mark.anyio
async def test_fake_provider_is_deterministic_and_network_free() -> None:
    provider = FakeProvider()
    health = await provider.health_check()
    response = await provider.generate_structured(ProviderRequest(operation="test", payload={"value": 1}))
    assert health.healthy is True
    assert health.provider == "fake"
    assert response.data == {"operation": "test", "payload": {"value": 1}}
    assert response.request_id == "fake-2"
    assert provider.call_count == 2


@pytest.mark.anyio
@pytest.mark.parametrize(("mode", "error_type"), [
    ("timeout", AIProviderTimeoutError),
    ("rateLimit", AIProviderRateLimitError),
    ("failure", AIProviderError),
])
async def test_fake_provider_can_simulate_failures(mode: str, error_type: type[Exception]) -> None:
    with pytest.raises(error_type):
        await FakeProvider(mode=mode).health_check()
