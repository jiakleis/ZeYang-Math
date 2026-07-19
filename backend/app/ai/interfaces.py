from typing import Protocol

from .commands import ProviderRequest
from .results import ProviderHealthResult, ProviderResponse


class AIProvider(Protocol):
    name: str
    model: str

    async def health_check(self) -> ProviderHealthResult: ...

    async def generate_structured(self, request: ProviderRequest) -> ProviderResponse: ...
