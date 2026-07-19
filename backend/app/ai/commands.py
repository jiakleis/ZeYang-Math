from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True, slots=True)
class ProviderRequest:
    operation: str
    payload: dict[str, Any] = field(default_factory=dict)
    schema_version: str = "provider-request.v1"


@dataclass(frozen=True, slots=True)
class AIHealthCommand:
    operation: str = "healthCheck"
