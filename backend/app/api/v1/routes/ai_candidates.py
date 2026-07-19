from fastapi import APIRouter, Depends, HTTPException, Path, Query
from sqlalchemy.orm import Session

from app.ai.schemas import AICandidateData, AICandidateListData, CandidateReviewRequest
from app.database import get_db
from app.schemas.common import ApiResponse
from app.schemas.entities import QuestionRead
from app.services import AICandidatePublishService, AICandidateReviewService, AICandidateService


router = APIRouter(prefix="/ai/candidates", tags=["ai-candidates"])


def get_candidate_service(session: Session = Depends(get_db)) -> AICandidateService:
    return AICandidateService(session)


def get_candidate_review_service(session: Session = Depends(get_db)) -> AICandidateReviewService:
    return AICandidateReviewService(session)


def get_candidate_publish_service(session: Session = Depends(get_db)) -> AICandidatePublishService:
    return AICandidatePublishService(session)


def _http_error(error: Exception) -> HTTPException:
    return HTTPException(status_code=404 if isinstance(error, LookupError) else 400, detail=str(error))


@router.get("", response_model=ApiResponse[AICandidateListData])
def list_candidates(
    status: str | None = Query(default=None),
    service: AICandidateService = Depends(get_candidate_service),
) -> ApiResponse[AICandidateListData]:
    items = service.list(status)
    return ApiResponse(data=AICandidateListData(
        items=[AICandidateData.model_validate(item) for item in items],
        total=len(items),
    ))


@router.get("/{candidate_id}", response_model=ApiResponse[AICandidateData])
def get_candidate(
    candidate_id: str = Path(min_length=1),
    service: AICandidateService = Depends(get_candidate_service),
) -> ApiResponse[AICandidateData]:
    candidate = service.get(candidate_id)
    if candidate is None:
        raise HTTPException(status_code=404, detail="AI_CANDIDATE_NOT_FOUND")
    return ApiResponse(data=AICandidateData.model_validate(candidate))


@router.post("/{candidate_id}/approve", response_model=ApiResponse[AICandidateData])
def approve_candidate(
    payload: CandidateReviewRequest,
    candidate_id: str = Path(min_length=1),
    service: AICandidateReviewService = Depends(get_candidate_review_service),
) -> ApiResponse[AICandidateData]:
    try:
        candidate = service.approve(candidate_id, payload.reviewer_id, payload.comment)
    except (LookupError, ValueError) as error:
        raise _http_error(error) from error
    return ApiResponse(data=AICandidateData.model_validate(candidate))


@router.post("/{candidate_id}/reject", response_model=ApiResponse[AICandidateData])
def reject_candidate(
    payload: CandidateReviewRequest,
    candidate_id: str = Path(min_length=1),
    service: AICandidateReviewService = Depends(get_candidate_review_service),
) -> ApiResponse[AICandidateData]:
    try:
        candidate = service.reject(candidate_id, payload.reviewer_id, payload.comment)
    except (LookupError, ValueError) as error:
        raise _http_error(error) from error
    return ApiResponse(data=AICandidateData.model_validate(candidate))


@router.post("/{candidate_id}/publish", response_model=ApiResponse[QuestionRead])
def publish_candidate(
    candidate_id: str = Path(min_length=1),
    service: AICandidatePublishService = Depends(get_candidate_publish_service),
) -> ApiResponse[QuestionRead]:
    try:
        question = service.publish(candidate_id)
    except (LookupError, ValueError, RuntimeError) as error:
        raise _http_error(error) from error
    return ApiResponse(data=QuestionRead.model_validate(question))


@router.post("/{candidate_id}/archive", response_model=ApiResponse[AICandidateData])
def archive_candidate(
    candidate_id: str = Path(min_length=1),
    service: AICandidateService = Depends(get_candidate_service),
) -> ApiResponse[AICandidateData]:
    try:
        candidate = service.archive(candidate_id)
    except (LookupError, ValueError) as error:
        raise _http_error(error) from error
    return ApiResponse(data=AICandidateData.model_validate(candidate))
