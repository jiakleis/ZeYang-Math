class AIError(Exception):
    code = "AI_ERROR"


class AIConfigurationError(AIError):
    code = "AI_CONFIGURATION_ERROR"


class CredentialStoreError(AIConfigurationError):
    code = "AI_CREDENTIAL_STORE_ERROR"


class CredentialStoreUnavailableError(CredentialStoreError):
    code = "AI_CREDENTIAL_STORE_UNAVAILABLE"


class AICredentialNotConfiguredError(AIConfigurationError):
    code = "AI_CREDENTIAL_NOT_CONFIGURED"


class AINetworkDisabledError(AIConfigurationError):
    code = "AI_NETWORK_DISABLED"


class AIProviderError(AIError):
    code = "AI_PROVIDER_ERROR"

    def __init__(self, *args, retryable: bool = True) -> None:
        super().__init__(*args)
        self.retryable = retryable


class AIProviderTimeoutError(AIProviderError):
    code = "AI_PROVIDER_TIMEOUT"


class AIProviderRateLimitError(AIProviderError):
    code = "AI_PROVIDER_RATE_LIMIT"


class AIValidationError(AIError):
    code = "AI_VALIDATION_ERROR"


class AIPromptVersionNotFoundError(AIError):
    code = "AI_PROMPT_VERSION_NOT_FOUND"


class AIOutputSchemaInvalidError(AIError):
    code = "AI_OUTPUT_SCHEMA_INVALID"

    def __init__(
        self,
        *args: object,
        validation_summary: str | None = None,
    ) -> None:
        super().__init__(*args)
        self.validation_summary = validation_summary


class AIGenerationValidationError(AIError):
    code = "AI_VALIDATION_FAILED"
