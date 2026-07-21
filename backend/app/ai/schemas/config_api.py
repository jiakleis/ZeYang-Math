from typing import Literal

from pydantic import ConfigDict, Field, SecretStr, model_validator

from app.schemas.common import SchemaBase


class AIConfigResponse(SchemaBase):
    application_mode: str
    ai_enabled: bool
    provider: str
    model: str
    network_enabled: bool
    has_credential: bool
    ready: bool


class UpdateAIConfigRequest(SchemaBase):
    model_config = ConfigDict(
        alias_generator=SchemaBase.model_config["alias_generator"],
        populate_by_name=True,
        extra="forbid",
    )

    ai_enabled: bool | None = None
    provider: Literal["fake", "deepseek"] | None = None
    model: str | None = Field(default=None, min_length=1, max_length=100)
    network_enabled: bool | None = None

    @model_validator(mode="after")
    def require_update(self) -> "UpdateAIConfigRequest":
        if not self.model_fields_set:
            raise ValueError("At least one configuration field is required")
        return self


class DeepSeekCredentialRequest(SchemaBase):
    model_config = ConfigDict(
        alias_generator=SchemaBase.model_config["alias_generator"],
        populate_by_name=True,
        extra="forbid",
    )

    api_key: SecretStr = Field(min_length=1, max_length=4096)


class CredentialStatusResponse(SchemaBase):
    has_credential: bool


class AIConnectionTestResponse(SchemaBase):
    provider: str
    model: str
    latency: int
