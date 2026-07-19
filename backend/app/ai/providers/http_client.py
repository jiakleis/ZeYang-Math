from urllib.parse import urlparse

import httpx

from app.ai.errors import AIConfigurationError, AINetworkDisabledError

from .deepseek_models import DeepSeekChatCompletionRequest, DeepSeekHttpResponse


class DeepSeekHttpClient:
    """HTTPS-only transport. It has no knowledge of prompts, candidates, or validation."""

    def __init__(
        self,
        *,
        network_enabled: bool,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self.network_enabled = network_enabled
        self._transport = transport

    def __repr__(self) -> str:
        return f"DeepSeekHttpClient(network_enabled={self.network_enabled!r})"

    async def post_chat_completion(
        self,
        request: DeepSeekChatCompletionRequest,
    ) -> DeepSeekHttpResponse:
        if not self.network_enabled:
            raise AINetworkDisabledError("AI network access is disabled")
        self._validate_url(request.url)
        timeout = httpx.Timeout(
            connect=request.connect_timeout,
            read=request.read_timeout,
            write=request.read_timeout,
            pool=request.connect_timeout,
        )
        try:
            async with httpx.AsyncClient(
                verify=True,
                timeout=timeout,
                transport=self._transport,
            ) as client:
                return await client.post(
                    request.url,
                    headers={
                        "Authorization": f"Bearer {request.api_key}",
                        "Content-Type": "application/json",
                    },
                    json=request.payload,
                )
        except httpx.TimeoutException as error:
            raise TimeoutError("DeepSeek HTTP request timed out") from error
        except httpx.HTTPError as error:
            raise RuntimeError("DeepSeek HTTP request failed") from error

    @staticmethod
    def _validate_url(url: str) -> None:
        parsed = urlparse(url)
        if parsed.scheme != "https" or not parsed.hostname:
            raise AIConfigurationError("DeepSeek URL must use HTTPS")
        if parsed.username or parsed.password:
            raise AIConfigurationError("DeepSeek URL cannot contain credentials")
