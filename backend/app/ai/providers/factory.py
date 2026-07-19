from app.ai.errors import AIConfigurationError
from app.ai.interfaces import AIProvider
from app.core.config import Settings

from .deepseek import DeepSeekProvider
from .deepseek_models import DeepSeekHttpTransport
from .fake import FakeProvider
from .http_client import DeepSeekHttpClient
from app.ai.errors import AINetworkDisabledError


def get_ai_provider(
    settings: Settings,
    *,
    fake_mode: str = "success",
    http_client: DeepSeekHttpTransport | None = None,
) -> AIProvider:
    """Create the configured provider without exposing provider selection to business services."""
    if settings.ai_provider == "fake":
        return FakeProvider(model=settings.ai_model, mode=fake_mode)
    if settings.ai_provider == "deepseek":
        if not settings.deepseek_api_key.strip():
            raise AIConfigurationError("DeepSeek API key is not configured")
        if http_client is None:
            if not settings.ai_network_enabled:
                raise AINetworkDisabledError("AI network access is disabled")
            if not settings.real_ai_test:
                raise AINetworkDisabledError("Real AI execution is disabled")
            if not settings.deepseek_base_url.strip():
                raise AIConfigurationError("DeepSeek base URL is not configured")
            http_client = DeepSeekHttpClient(network_enabled=True)
        endpoint = f"{settings.deepseek_base_url.rstrip('/')}/chat/completions" if settings.deepseek_base_url else "https://api.deepseek.com/chat/completions"
        return DeepSeekProvider(
            api_key=settings.deepseek_api_key,
            http_client=http_client,
            model=settings.ai_model,
            max_tokens=settings.ai_max_output_tokens,
            timeout_seconds=settings.ai_timeout_seconds,
            endpoint=endpoint,
        )
    raise AIConfigurationError("Unsupported AI provider")
