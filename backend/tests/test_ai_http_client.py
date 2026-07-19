import json
from pathlib import Path

import httpx
import pytest

from app.ai.errors import AIConfigurationError, AINetworkDisabledError
from app.ai.providers import DeepSeekHttpClient
from app.ai.providers.deepseek_models import DeepSeekChatCompletionRequest


def request(*, url: str = "https://api.deepseek.example/chat/completions") -> DeepSeekChatCompletionRequest:
    return DeepSeekChatCompletionRequest(
        url=url,
        api_key="secret-key",
        payload={"model": "deepseek-chat", "messages": []},
        connect_timeout=3,
        read_timeout=9,
    )


@pytest.mark.anyio
async def test_http_client_posts_json_over_https_with_authorization() -> None:
    captured: dict = {}

    async def handler(http_request: httpx.Request) -> httpx.Response:
        captured["url"] = str(http_request.url)
        captured["authorization"] = http_request.headers["Authorization"]
        captured["payload"] = json.loads(http_request.content)
        return httpx.Response(200, json={"ok": True})

    client = DeepSeekHttpClient(network_enabled=True, transport=httpx.MockTransport(handler))
    response = await client.post_chat_completion(request())
    assert response.status_code == 200
    assert captured == {
        "url": "https://api.deepseek.example/chat/completions",
        "authorization": "Bearer secret-key",
        "payload": {"model": "deepseek-chat", "messages": []},
    }


@pytest.mark.anyio
async def test_network_disabled_stops_before_transport() -> None:
    called = False

    async def handler(_request: httpx.Request) -> httpx.Response:
        nonlocal called
        called = True
        return httpx.Response(200)

    client = DeepSeekHttpClient(network_enabled=False, transport=httpx.MockTransport(handler))
    with pytest.raises(AINetworkDisabledError) as error:
        await client.post_chat_completion(request())
    assert error.value.code == "AI_NETWORK_DISABLED"
    assert called is False


@pytest.mark.anyio
@pytest.mark.parametrize("url", [
    "http://api.deepseek.example/chat/completions",
    "not-a-url",
    "https://user:password@api.deepseek.example/chat/completions",
])
async def test_client_rejects_unsafe_url_before_transport(url: str) -> None:
    client = DeepSeekHttpClient(network_enabled=True, transport=httpx.MockTransport(lambda _request: None))
    with pytest.raises(AIConfigurationError):
        await client.post_chat_completion(request(url=url))


@pytest.mark.anyio
async def test_httpx_timeout_is_sanitized() -> None:
    async def handler(http_request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectTimeout("secret-key timeout dump", request=http_request)

    client = DeepSeekHttpClient(network_enabled=True, transport=httpx.MockTransport(handler))
    with pytest.raises(TimeoutError) as error:
        await client.post_chat_completion(request())
    assert "secret-key" not in str(error.value)


def test_request_and_client_repr_hide_key_and_payload() -> None:
    item = request()
    client = DeepSeekHttpClient(network_enabled=False)
    assert "secret-key" not in repr(item)
    assert "messages" not in repr(item)
    assert "secret-key" not in repr(client)


def test_tls_verification_is_never_disabled_in_client_source() -> None:
    source = Path(__file__).resolve().parents[1].joinpath(
        "app", "ai", "providers", "http_client.py"
    ).read_text(encoding="utf-8")
    assert "verify=True" in source
    assert "verify=False" not in source
