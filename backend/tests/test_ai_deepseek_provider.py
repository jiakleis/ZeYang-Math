from dataclasses import dataclass
from typing import Any

import pytest

from app.ai.commands import ProviderRequest
from app.ai.errors import (
    AIConfigurationError,
    AIOutputSchemaInvalidError,
    AIProviderError,
    AIProviderRateLimitError,
    AIProviderTimeoutError,
)
from app.ai.providers import DeepSeekProvider


@dataclass
class FakeHttpResponse:
    status_code: int = 200
    payload: Any = None
    json_error: Exception | None = None

    def json(self) -> Any:
        if self.json_error is not None:
            raise self.json_error
        return self.payload


class FakeHttpClient:
    def __init__(self, response: FakeHttpResponse | None = None, error: Exception | None = None) -> None:
        self.response = response or FakeHttpResponse(payload=successful_payload())
        self.error = error
        self.calls: list[dict[str, Any]] = []

    async def post_chat_completion(self, request: Any) -> FakeHttpResponse:
        self.calls.append(request)
        if self.error is not None:
            raise self.error
        return self.response


def successful_payload() -> dict[str, Any]:
    return {
        "id": "req001",
        "model": "deepseek-chat",
        "choices": [{
            "message": {"content": '{"schemaVersion":"question-generation.v1","questions":[]}'},
            "finish_reason": "stop",
        }],
        "usage": {"prompt_tokens": 100, "completion_tokens": 50},
    }


def provider_request() -> ProviderRequest:
    return ProviderRequest(
        operation="generateQuestions",
        schema_version="question-generation.v1",
        payload={"systemPrompt": "system rules", "userPrompt": "generate one question"},
    )


@pytest.mark.anyio
async def test_successful_response_is_converted_to_provider_response() -> None:
    client = FakeHttpClient()
    provider = DeepSeekProvider(api_key="secret-key", http_client=client)
    result = await provider.generate_structured(provider_request())
    assert result.provider == "deepseek"
    assert result.model == "deepseek-chat"
    assert result.request_id == "req001"
    assert result.finish_reason == "stop"
    assert result.data == {"schemaVersion": "question-generation.v1", "questions": []}
    assert result.usage.input_tokens == 100
    assert result.usage.output_tokens == 50
    assert result.usage.total_tokens == 150


@pytest.mark.anyio
async def test_provider_request_is_converted_to_deepseek_format() -> None:
    client = FakeHttpClient()
    provider = DeepSeekProvider(
        api_key="secret-key", http_client=client, model="configured-model", max_tokens=512, timeout_seconds=12,
    )
    await provider.generate_structured(provider_request())
    call = client.calls[0]
    assert call.payload == {
        "model": "configured-model",
        "messages": [
            {"role": "system", "content": "system rules"},
            {"role": "user", "content": "generate one question"},
        ],
        "response_format": {"type": "json_object"},
        "max_tokens": 512,
        "stream": False,
    }
    assert call.connect_timeout == 12
    assert call.read_timeout == 12
    assert call.api_key == "secret-key"
    assert "secret-key" not in repr(call)


@pytest.mark.anyio
async def test_health_check_does_not_access_network_in_mock_phase() -> None:
    client = FakeHttpClient(error=AssertionError("network must not be called"))
    result = await DeepSeekProvider(api_key="secret-key", http_client=client).health_check()
    assert result.healthy is False
    assert result.reason == "networkCheckNotImplemented"
    assert client.calls == []


@pytest.mark.anyio
async def test_timeout_is_mapped() -> None:
    provider = DeepSeekProvider(
        api_key="secret-key", http_client=FakeHttpClient(error=TimeoutError("secret-key raw timeout")),
    )
    with pytest.raises(AIProviderTimeoutError) as error:
        await provider.generate_structured(provider_request())
    assert error.value.code == "AI_PROVIDER_TIMEOUT"
    assert "secret-key" not in str(error.value)


@pytest.mark.anyio
@pytest.mark.parametrize(
    ("status", "error_type", "code"),
    [
        (429, AIProviderRateLimitError, "AI_PROVIDER_RATE_LIMIT"),
        (500, AIProviderError, "AI_PROVIDER_ERROR"),
        (401, AIConfigurationError, "AI_CONFIGURATION_ERROR"),
    ],
)
async def test_http_errors_are_mapped(status: int, error_type: type[Exception], code: str) -> None:
    provider = DeepSeekProvider(
        api_key="secret-key", http_client=FakeHttpClient(FakeHttpResponse(status_code=status, payload={})),
    )
    with pytest.raises(error_type) as error:
        await provider.generate_structured(provider_request())
    assert error.value.code == code  # type: ignore[attr-defined]
    assert "secret-key" not in str(error.value)


@pytest.mark.anyio
@pytest.mark.parametrize("response", [
    FakeHttpResponse(json_error=ValueError("not json")),
    FakeHttpResponse(payload={"id": "req001", "choices": [{"message": {"content": "not json"}}]}),
    FakeHttpResponse(payload={"id": "req001", "choices": []}),
])
async def test_invalid_json_or_schema_is_rejected(response: FakeHttpResponse) -> None:
    provider = DeepSeekProvider(api_key="secret-key", http_client=FakeHttpClient(response))
    with pytest.raises(AIOutputSchemaInvalidError) as error:
        await provider.generate_structured(provider_request())
    assert error.value.code == "AI_OUTPUT_SCHEMA_INVALID"
    assert "secret-key" not in str(error.value)


@pytest.mark.anyio
async def test_unexpected_transport_error_is_sanitized() -> None:
    provider = DeepSeekProvider(
        api_key="secret-key", http_client=FakeHttpClient(error=RuntimeError("secret-key transport dump")),
    )
    with pytest.raises(AIProviderError) as error:
        await provider.generate_structured(provider_request())
    assert str(error.value) == "DeepSeek request failed"
    assert "secret-key" not in str(error.value)


@pytest.mark.anyio
async def test_key_is_absent_from_repr_response_and_exception() -> None:
    provider = DeepSeekProvider(api_key="secret-key", http_client=FakeHttpClient())
    assert "secret-key" not in repr(provider)
    result = await provider.generate_structured(provider_request())
    assert "secret-key" not in repr(result)
    assert not hasattr(result, "api_key")


def test_missing_key_is_configuration_error() -> None:
    with pytest.raises(AIConfigurationError) as error:
        DeepSeekProvider(api_key="", http_client=FakeHttpClient())
    assert error.value.code == "AI_CONFIGURATION_ERROR"
