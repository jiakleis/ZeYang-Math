from collections.abc import Awaitable, Callable
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Path, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.routing import APIRoute
from sqlalchemy.orm import Session

from app.ai.errors import (
    AIConfigurationError,
    AIOutputSchemaInvalidError,
    AIPromptVersionNotFoundError,
    AIProviderError,
)
from app.ai.generation_models import GenerateQuestionsCommand
from app.ai.generation_service import AIQuestionGenerationService
from app.ai.retry import AIRetryPolicy
from app.ai.schemas import (
    CandidateResponse,
    CandidateValidationResponse,
    GenerateCandidatesRequest,
    GenerateCandidatesResponse,
    GenerationBatchResponse,
)
from app.ai.providers.deepseek_models import DeepSeekHttpTransport
from app.ai.interfaces import AIProvider
from app.ai.configuration_api_service import AIConfigurationAPIService
from app.api.v1.routes.ai_config import get_ai_config_api_service
from app.core.config import get_settings
from app.database import get_db
from app.schemas.common import ApiResponse
from app.services.ai_candidate_service import AICandidateService


class AIGenerationRoute(APIRoute):
    """Keep this API's public validation contract at HTTP 400."""

    def get_route_handler(self) -> Callable[[Request], Awaitable[Response]]:
        original_handler = super().get_route_handler()

        async def validation_aware_handler(request: Request) -> Response:
            try:
                return await original_handler(request)
            except RequestValidationError as error:
                raise HTTPException(status_code=400, detail="VALIDATION_ERROR") from error

        return validation_aware_handler


router = APIRouter(
    prefix="/ai/generation",
    tags=["ai-generation"],
    route_class=AIGenerationRoute,
)


def get_deepseek_http_client() -> DeepSeekHttpTransport | None:
    """No production transport is installed during the full-Mock phase."""
    return None


def get_generation_ai_provider(
    http_client: DeepSeekHttpTransport | None = Depends(get_deepseek_http_client),
    configuration: AIConfigurationAPIService = Depends(get_ai_config_api_service),
) -> AIProvider:
    try:
        return configuration.create_provider(
            fake_mode="validQuestions",
            http_client=http_client,
        )
    except AIConfigurationError as error:
        raise HTTPException(status_code=503, detail=error.code) from error


def get_ai_question_generation_service(
    session: Session = Depends(get_db),
    provider: AIProvider = Depends(get_generation_ai_provider),
) -> AIQuestionGenerationService:
    settings = get_settings()
    return AIQuestionGenerationService(
        session,
        provider,
        candidate_service=AICandidateService(session),
        retry_policy=AIRetryPolicy(settings.ai_max_retries),
    )


def _candidate_response(item: Any) -> CandidateResponse:
    candidate = item.candidate
    return CandidateResponse(
        candidate_id=candidate.candidate_id,
        question_type=candidate.question_type,
        difficulty=candidate.difficulty,
        stem=candidate.stem,
        options=candidate.options,
        standard_answer=candidate.standard_answer,
        explanation=candidate.explanation,
        key_steps=candidate.key_steps,
        common_mistakes=candidate.common_mistakes,
        total_score=candidate.total_score,
        validation=CandidateValidationResponse.model_validate(
            item.validation_result.model_dump()
        ),
    )


@router.post("/candidates", response_model=ApiResponse[GenerateCandidatesResponse])
async def generate_candidates(
    payload: GenerateCandidatesRequest,
    service: AIQuestionGenerationService = Depends(get_ai_question_generation_service),
) -> ApiResponse[GenerateCandidatesResponse]:
    command = GenerateQuestionsCommand(
        knowledge_point_id=payload.knowledge_point_id,
        knowledge_point_name=payload.knowledge_point_name,
        grade_scope="中考综合",
        exam_category="未指定",
        category="未指定",
        difficulty=payload.difficulty,
        question_types=tuple(payload.question_types),
        requested_count=payload.count,
        prompt_version=payload.prompt_version,
    )
    try:
        result = await service.generate_questions(command)
    except AIPromptVersionNotFoundError as error:
        raise HTTPException(status_code=400, detail=error.code) from error
    except AIOutputSchemaInvalidError as error:
        raise HTTPException(status_code=502, detail=error.code) from error
    except AIProviderError as error:
        raise HTTPException(status_code=503, detail=error.code) from error
    except AIConfigurationError as error:
        raise HTTPException(status_code=503, detail=error.code) from error

    return ApiResponse(data=GenerateCandidatesResponse(
        batch_id=result.batch_id,
        status=result.status,
        requested_count=result.requested_count,
        generated_count=result.generated_count,
        valid_count=result.valid_count,
        invalid_count=result.invalid_count,
        candidates=[_candidate_response(item) for item in result.candidates],
    ))


@router.get("/batches/{batch_id}", response_model=ApiResponse[GenerationBatchResponse])
def get_generation_batch(
    batch_id: str = Path(min_length=1),
    service: AIQuestionGenerationService = Depends(get_ai_question_generation_service),
) -> ApiResponse[GenerationBatchResponse]:
    batch = service.get_batch(batch_id)
    if batch is None:
        raise HTTPException(status_code=404, detail="AI_GENERATION_BATCH_NOT_FOUND")
    return ApiResponse(data=GenerationBatchResponse.model_validate(batch))
