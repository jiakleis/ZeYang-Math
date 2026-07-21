from functools import lru_cache
from collections.abc import Awaitable, Callable

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.routing import APIRoute

from app.ai.configuration import (
    AIAppConfig,
    AIConfigurationService,
    AppConfigStore,
    ApplicationMode,
)
from app.ai.configuration_api_service import AIConfigurationAPIService
from app.ai.credentials import WindowsCredentialStore
from app.ai.errors import AIError
from app.ai.schemas.config_api import (
    AIConfigResponse,
    AIConnectionTestResponse,
    CredentialStatusResponse,
    DeepSeekCredentialRequest,
    UpdateAIConfigRequest,
)
from app.core.config import get_settings
from app.schemas.common import ApiResponse


class AIConfigRoute(APIRoute):
    """Reject invalid configuration bodies without reflecting their content."""

    def get_route_handler(self) -> Callable[[Request], Awaitable[Response]]:
        original_handler = super().get_route_handler()

        async def redacted_validation_handler(request: Request) -> Response:
            try:
                return await original_handler(request)
            except RequestValidationError as error:
                raise HTTPException(status_code=400, detail="VALIDATION_ERROR") from error

        return redacted_validation_handler


router = APIRouter(prefix="/ai", tags=["ai-config"], route_class=AIConfigRoute)


@lru_cache
def get_ai_config_api_service() -> AIConfigurationAPIService:
    settings = get_settings()
    try:
        mode = ApplicationMode(settings.application_mode)
    except ValueError as error:
        raise RuntimeError("Invalid application mode") from error
    initial = AIAppConfig(
        application_mode=mode,
        ai_enabled=settings.ai_enabled,
        network_enabled=settings.ai_network_enabled,
        provider=settings.ai_provider,
        model=settings.ai_model,
    )
    return AIConfigurationAPIService(
        AIConfigurationService(AppConfigStore(initial), settings),
        WindowsCredentialStore(),
        settings,
    )


def _config_response(service: AIConfigurationAPIService) -> AIConfigResponse:
    effective, has_credential, ready = service.status()
    return AIConfigResponse(
        application_mode=effective.application_mode.value,
        ai_enabled=effective.ai_enabled,
        provider=effective.provider,
        model=effective.model,
        network_enabled=effective.network_enabled,
        has_credential=has_credential,
        ready=ready,
    )


def _safe_http_error(error: AIError) -> HTTPException:
    return HTTPException(status_code=403 if error.code == "AI_CONFIGURATION_ERROR" else 503, detail=error.code)


@router.get("/config", response_model=ApiResponse[AIConfigResponse])
def get_ai_config(
    service: AIConfigurationAPIService = Depends(get_ai_config_api_service),
) -> ApiResponse[AIConfigResponse]:
    try:
        data = _config_response(service)
    except AIError as error:
        raise _safe_http_error(error) from None
    return ApiResponse(data=data)


@router.put("/config", response_model=ApiResponse[AIConfigResponse])
def update_ai_config(
    payload: UpdateAIConfigRequest,
    service: AIConfigurationAPIService = Depends(get_ai_config_api_service),
) -> ApiResponse[AIConfigResponse]:
    try:
        service.update(payload)
        data = _config_response(service)
    except AIError as error:
        raise _safe_http_error(error) from None
    return ApiResponse(data=data)


@router.put(
    "/credentials/deepseek",
    response_model=ApiResponse[CredentialStatusResponse],
)
def save_deepseek_credential(
    payload: DeepSeekCredentialRequest,
    service: AIConfigurationAPIService = Depends(get_ai_config_api_service),
) -> ApiResponse[CredentialStatusResponse]:
    try:
        has_credential = service.save_credential(payload.api_key.get_secret_value())
    except AIError as error:
        raise _safe_http_error(error) from None
    return ApiResponse(data=CredentialStatusResponse(has_credential=has_credential))


@router.delete(
    "/credentials/deepseek",
    response_model=ApiResponse[CredentialStatusResponse],
)
def delete_deepseek_credential(
    service: AIConfigurationAPIService = Depends(get_ai_config_api_service),
) -> ApiResponse[CredentialStatusResponse]:
    try:
        has_credential = service.delete_credential()
    except AIError as error:
        raise _safe_http_error(error) from None
    return ApiResponse(data=CredentialStatusResponse(has_credential=has_credential))


@router.post("/config/test", response_model=ApiResponse[AIConnectionTestResponse])
async def test_ai_connection(
    service: AIConfigurationAPIService = Depends(get_ai_config_api_service),
) -> ApiResponse[AIConnectionTestResponse]:
    try:
        provider, model, latency = await service.test_connection()
    except AIError as error:
        raise _safe_http_error(error) from None
    return ApiResponse(data=AIConnectionTestResponse(
        provider=provider,
        model=model,
        latency=latency,
    ))
