import json
from typing import Any

from app.ai.commands import ProviderRequest
from app.ai.errors import (
    AIConfigurationError,
    AIError,
    AIOutputSchemaInvalidError,
    AIProviderError,
    AIProviderRateLimitError,
    AIProviderTimeoutError,
)
from app.ai.results import ProviderHealthResult, ProviderResponse, ProviderUsage

from .deepseek_models import DeepSeekChatCompletionRequest, DeepSeekHttpTransport


class DeepSeekProvider:
    """DeepSeek protocol adapter with an injected HTTP transport."""

    name = "deepseek"

    def __init__(
        self,
        *,
        api_key: str,
        http_client: DeepSeekHttpTransport,
        model: str = "deepseek-chat",
        max_tokens: int = 4096,
        timeout_seconds: float = 30,
        endpoint: str = "https://api.deepseek.com/chat/completions",
    ) -> None:
        if not api_key.strip():
            raise AIConfigurationError("DeepSeek API key is not configured")
        if max_tokens <= 0 or timeout_seconds <= 0:
            raise AIConfigurationError("DeepSeek provider limits are invalid")
        self._api_key = api_key
        self._http_client = http_client
        self.model = model
        self.max_tokens = max_tokens
        self.timeout_seconds = timeout_seconds
        self.endpoint = endpoint

    def __repr__(self) -> str:
        return (
            f"DeepSeekProvider(model={self.model!r}, max_tokens={self.max_tokens!r}, "
            f"timeout_seconds={self.timeout_seconds!r})"
        )

    async def health_check(self) -> ProviderHealthResult:
        # Network health probing is intentionally deferred to a later phase.
        return ProviderHealthResult(
            healthy=False,
            provider=self.name,
            model=self.model,
            reason="networkCheckNotImplemented",
        )

    async def generate_structured(self, request: ProviderRequest) -> ProviderResponse:
        body = self._request_body(request)
        try:
            response = await self._http_client.post_chat_completion(
                DeepSeekChatCompletionRequest(
                    url=self.endpoint,
                    api_key=self._api_key,
                    payload=body,
                    connect_timeout=self.timeout_seconds,
                    read_timeout=self.timeout_seconds,
                )
            )
        except AIError:
            raise
        except TimeoutError as error:
            raise AIProviderTimeoutError("DeepSeek request timed out") from error
        except Exception as error:
            raise AIProviderError("DeepSeek request failed") from error

        self._raise_for_status(response.status_code)
        try:
            payload = response.json()
        except Exception as error:
            raise AIOutputSchemaInvalidError("DeepSeek response is not valid JSON") from error
        return self._provider_response(payload)

    def _request_body(self, request: ProviderRequest) -> dict[str, Any]:
        system_prompt = request.payload.get("systemPrompt")
        user_prompt = request.payload.get("userPrompt")
        if not isinstance(system_prompt, str) or not system_prompt.strip():
            raise AIProviderError("Provider request system prompt is invalid")
        if not isinstance(user_prompt, str) or not user_prompt.strip():
            raise AIProviderError("Provider request user prompt is invalid")
        return {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "response_format": {"type": "json_object"},
            "max_tokens": self.max_tokens,
            "stream": False,
        }

    @staticmethod
    def _raise_for_status(status_code: int) -> None:
        if status_code in {401, 403}:
            raise AIConfigurationError("DeepSeek credentials were rejected")
        if status_code == 429:
            raise AIProviderRateLimitError("DeepSeek rate limit exceeded")
        if status_code >= 500:
            raise AIProviderError("DeepSeek service failed")
        if status_code >= 400:
            raise AIProviderError("DeepSeek request was rejected", retryable=False)

    def _provider_response(self, payload: Any) -> ProviderResponse:
        try:
            if not isinstance(payload, dict):
                raise TypeError("response must be an object")
            choices = payload["choices"]
            first_choice = choices[0]
            content = first_choice["message"]["content"]
            parsed = json.loads(content)
            if not isinstance(parsed, dict):
                raise TypeError("structured output must be an object")
            usage = payload.get("usage") or {}
            input_tokens = int(usage.get("prompt_tokens", 0))
            output_tokens = int(usage.get("completion_tokens", 0))
            if input_tokens < 0 or output_tokens < 0:
                raise ValueError("token usage cannot be negative")
        except (KeyError, IndexError, TypeError, ValueError, json.JSONDecodeError) as error:
            raise AIOutputSchemaInvalidError("DeepSeek response schema is invalid") from error
        return ProviderResponse(
            data=parsed,
            provider=self.name,
            model=str(payload.get("model") or self.model),
            request_id=str(payload["id"]) if payload.get("id") is not None else None,
            finish_reason=first_choice.get("finish_reason"),
            usage=ProviderUsage(input_tokens=input_tokens, output_tokens=output_tokens),
        )
