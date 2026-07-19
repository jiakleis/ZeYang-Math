from dataclasses import dataclass, field
from typing import Any, Protocol


class DeepSeekHttpResponse(Protocol):
    status_code: int

    def json(self) -> Any: ...


@dataclass(frozen=True, slots=True)
class DeepSeekChatCompletionRequest:
    url: str
    api_key: str = field(repr=False)
    payload: dict[str, Any] = field(repr=False)
    connect_timeout: float = 30
    read_timeout: float = 30

    def __repr__(self) -> str:
        return (
            f"DeepSeekChatCompletionRequest(url={self.url!r}, "
            f"connect_timeout={self.connect_timeout!r}, read_timeout={self.read_timeout!r})"
        )


class DeepSeekHttpTransport(Protocol):
    async def post_chat_completion(
        self,
        request: DeepSeekChatCompletionRequest,
    ) -> DeepSeekHttpResponse: ...


@dataclass(frozen=True, slots=True)
class DeepSeekUsage:
    prompt_tokens: int = 0
    completion_tokens: int = 0
