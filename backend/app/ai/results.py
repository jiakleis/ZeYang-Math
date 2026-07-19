from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True, slots=True)
class ProviderUsage:
    input_tokens: int = 0
    output_tokens: int = 0

    @property
    def total_tokens(self) -> int:
        return self.input_tokens + self.output_tokens


@dataclass(frozen=True, slots=True)
class ProviderHealthResult:
    healthy: bool
    provider: str
    model: str
    latency_ms: int = 0
    reason: str | None = None


@dataclass(frozen=True, slots=True)
class ProviderResponse:
    data: dict[str, Any]
    provider: str
    model: str
    request_id: str | None = None
    finish_reason: str | None = None
    usage: ProviderUsage = field(default_factory=ProviderUsage)


@dataclass(frozen=True, slots=True)
class AIHealthResult:
    enabled: bool
    configured: bool
    provider: str
    model: str
    healthy: bool
    latency_ms: int = 0
    reason: str | None = None
    trace_id: str | None = None
