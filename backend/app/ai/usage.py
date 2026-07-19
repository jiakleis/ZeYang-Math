from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class AIProviderAttempt:
    attempt: int
    status: str
    latency_ms: int
    input_tokens: int | None = None
    output_tokens: int | None = None
    total_tokens: int | None = None
    provider_request_id: str | None = None
    error_code: str | None = None
