from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.ai.errors import AIConfigurationError, AIProviderError
from app.ai.providers import get_ai_provider
from app.ai.service import AIService
from app.core.config import Settings, get_settings
from app.database import get_db
from app.schemas.common import ApiResponse
from app.schemas.entities import AIHealthData, AIStatusData

router = APIRouter(prefix="/ai", tags=["ai"])


def get_ai_service(session: Session = Depends(get_db)) -> AIService:
    settings = get_settings()
    return AIService(session, settings, get_ai_provider(settings))


@router.get("/status", response_model=ApiResponse[AIStatusData])
def ai_status(service: AIService = Depends(get_ai_service)) -> ApiResponse[AIStatusData]:
    result = service.status()
    return ApiResponse(data=AIStatusData(
        enabled=result.enabled,
        provider=result.provider,
        model=result.model,
        configured=result.configured,
    ))


@router.get("/health", response_model=ApiResponse[AIHealthData])
async def ai_health(service: AIService = Depends(get_ai_service)) -> ApiResponse[AIHealthData]:
    try:
        result = await service.health_check()
    except AIConfigurationError as error:
        raise HTTPException(status_code=503, detail=error.code) from error
    except AIProviderError as error:
        raise HTTPException(status_code=503, detail=error.code) from error
    return ApiResponse(data=AIHealthData(
        enabled=result.enabled,
        provider=result.provider,
        model=result.model,
        configured=result.configured,
        healthy=result.healthy,
        latency_ms=result.latency_ms,
        reason=result.reason,
        trace_id=result.trace_id,
    ))
