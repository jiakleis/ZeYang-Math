from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class ProviderIdentity:
    name: str
    model: str
