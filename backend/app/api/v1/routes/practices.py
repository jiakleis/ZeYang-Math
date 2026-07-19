from fastapi import APIRouter, Depends, HTTPException, Path, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.common import ApiResponse
from app.schemas.entities import (
    AnswerRecordRead,
    AnswerSaveRequest,
    PracticeCreateRequest,
    PracticeAvailabilityData,
    PracticeDetail,
    PracticeQuestionItem,
    PracticeResultData,
    PracticeResultError,
    PracticeRecommendationData,
    PracticeSessionRead,
    PracticeSubmitData,
    QuestionRead,
)
from app.services import PracticeService

router = APIRouter(prefix="/practices", tags=["practices"])


def as_http_error(error: Exception) -> HTTPException:
    if isinstance(error, LookupError):
        return HTTPException(status_code=404, detail=str(error))
    return HTTPException(status_code=400, detail=str(error))


def build_detail(service: PracticeService, practice_id: str, *, available_count: int | None = None, adjustment_message: str | None = None) -> PracticeDetail:
    practice = service.get_practice(practice_id)
    if practice is None:
        raise HTTPException(status_code=404, detail="练习不存在")
    items = [
        PracticeQuestionItem(sequence=link.sequence, question=QuestionRead.model_validate(question))
        for link, question in service.get_practice_questions(practice_id)
    ]
    return PracticeDetail(
        practice=PracticeSessionRead.model_validate(practice),
        questions=items,
        available_count=available_count,
        adjustment_message=adjustment_message,
    )


@router.get("/availability", response_model=ApiResponse[PracticeAvailabilityData])
def get_practice_availability(
    knowledge_point_id: str = Query(alias="knowledgePointId"),
    difficulty: str = Query(),
    question_types: list[str] = Query(alias="questionTypes"),
    requested_count: int = Query(alias="requestedCount", gt=0, le=20),
    session: Session = Depends(get_db),
) -> ApiResponse[PracticeAvailabilityData]:
    available = PracticeService(session).available_count(
        knowledge_point_id=knowledge_point_id,
        difficulty=difficulty,
        question_types=question_types,
    )
    suggested = min(requested_count, available)
    if available == 0:
        message = "当前没有符合条件的练习题，请更换专题、题型或难度"
    elif available < requested_count:
        message = f"当前练习题较少，可完成 {suggested} 题"
    else:
        message = "当前选择可以开始练习"
    return ApiResponse(data=PracticeAvailabilityData(
        available_count=available,
        can_start=available > 0,
        suggested_count=suggested,
        message=message,
    ))


@router.get("/recommendation", response_model=ApiResponse[PracticeRecommendationData])
def get_practice_recommendation(
    grade: str = Query(),
    session: Session = Depends(get_db),
) -> ApiResponse[PracticeRecommendationData]:
    try:
        point_id, difficulty, types, count, available = PracticeService(session).recommend(grade)
    except LookupError as error:
        raise as_http_error(error) from error
    return ApiResponse(data=PracticeRecommendationData(
        knowledge_point_id=point_id,
        difficulty=difficulty,
        question_types=types,
        question_count=count,
        available_count=available,
    ))


@router.post("", response_model=ApiResponse[PracticeDetail], status_code=201)
def create_practice(payload: PracticeCreateRequest, session: Session = Depends(get_db)) -> ApiResponse[PracticeDetail]:
    service = PracticeService(session)
    available = service.available_count(
        knowledge_point_id=payload.knowledge_point_id,
        difficulty=payload.difficulty,
        question_types=payload.question_types,
    )
    try:
        practice = service.create_practice(payload)
    except ValueError as error:
        raise as_http_error(error) from error
    adjusted = practice.requested_question_count < payload.question_count
    message = "当前练习题较少，已调整为可完成数量" if adjusted else "练习已创建"
    return ApiResponse(
        data=build_detail(service, practice.id, available_count=available, adjustment_message=message if adjusted else None),
        message=message,
    )


@router.get("/{practice_id}", response_model=ApiResponse[PracticeDetail])
def get_practice(practice_id: str = Path(min_length=1), session: Session = Depends(get_db)) -> ApiResponse[PracticeDetail]:
    return ApiResponse(data=build_detail(PracticeService(session), practice_id))


@router.put("/{practice_id}/answers/{question_id}", response_model=ApiResponse[AnswerRecordRead])
def save_answer(
    payload: AnswerSaveRequest,
    practice_id: str = Path(min_length=1),
    question_id: str = Path(min_length=1),
    session: Session = Depends(get_db),
) -> ApiResponse[AnswerRecordRead]:
    try:
        answer = PracticeService(session).save_answer(practice_id, question_id, payload)
    except (LookupError, ValueError) as error:
        raise as_http_error(error) from error
    return ApiResponse(data=AnswerRecordRead.model_validate(answer), message="答案已保存")


@router.post("/{practice_id}/submit", response_model=ApiResponse[PracticeSubmitData])
def submit_practice(practice_id: str = Path(min_length=1), session: Session = Depends(get_db)) -> ApiResponse[PracticeSubmitData]:
    try:
        practice, graded_count, pending_count = PracticeService(session).submit_practice(practice_id)
    except (LookupError, ValueError) as error:
        raise as_http_error(error) from error
    return ApiResponse(data=PracticeSubmitData(
        practice_id=practice.id,
        status=practice.status,
        graded_count=graded_count,
        pending_count=pending_count,
    ), message="练习已提交")


@router.get("/{practice_id}/result", response_model=ApiResponse[PracticeResultData])
def get_practice_result(practice_id: str = Path(min_length=1), session: Session = Depends(get_db)) -> ApiResponse[PracticeResultData]:
    try:
        practice, answers, questions = PracticeService(session).result(practice_id)
    except LookupError as error:
        raise as_http_error(error) from error
    question_map = {question.id: question for question in questions}
    graded = [answer for answer in answers if answer.answer_status == "graded"]
    pending = [answer for answer in answers if answer.answer_status == "submitted"]
    errors = [
        PracticeResultError(
            question_id=answer.question_id,
            knowledge_point_id=question_map[answer.question_id].knowledge_point_id,
            student_answer=answer.student_answer,
            standard_answer=question_map[answer.question_id].standard_answer,
        )
        for answer in graded if answer.is_correct is False
    ]
    return ApiResponse(data=PracticeResultData(
        practice_id=practice.id,
        score=practice.score or 0,
        total_score=practice.total_score or 0,
        accuracy=practice.accuracy or 0,
        correct_count=sum(1 for answer in graded if answer.is_correct),
        graded_count=len(graded),
        pending_count=len(pending),
        unanswered_question_ids=[
            answer.question_id for answer in answers
            if answer.answer_status == "unanswered"
        ],
        errors=errors,
    ))
