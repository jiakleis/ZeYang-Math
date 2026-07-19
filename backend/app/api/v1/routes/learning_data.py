from datetime import datetime, time, timedelta, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import AnswerRecord, ErrorBook, KnowledgePoint, MasteryRecord, PracticeSession, Question
from app.schemas.common import ApiResponse
from app.schemas.entities import ErrorBookItem, ErrorBookListData, LearningOverviewData, MasteryItem, MasteryListData, RecentPracticeItem
from app.services.student_service import StudentService

router = APIRouter(tags=["learning-data"])


@router.get("/error-book", response_model=ApiResponse[ErrorBookListData])
def list_error_book(session: Session = Depends(get_db)) -> ApiResponse[ErrorBookListData]:
    student = StudentService(session).get_current()
    rows = session.execute(
        select(ErrorBook, Question, AnswerRecord)
        .join(Question, Question.id == ErrorBook.question_id)
        .join(AnswerRecord, AnswerRecord.id == ErrorBook.latest_answer_record_id)
        .where(ErrorBook.student_id == student.id)
        .order_by(ErrorBook.last_error_at.desc())
    ).all()
    items = [ErrorBookItem(
        id=error.id, question_id=question.id, title=question.stem,
        student_answer=answer.student_answer, standard_answer=question.standard_answer,
        error_reason=error.error_reason, knowledge_point_id=question.knowledge_point_id,
        knowledge_point_name=question.knowledge_point_name, status=error.status,
        last_error_at=error.last_error_at, review_count=error.review_count,
        explanation=question.explanation, key_steps=question.key_steps,
        common_mistakes=question.common_mistakes,
    ) for error, question, answer in rows]
    return ApiResponse(data=ErrorBookListData(items=items, total=len(items)))


@router.get("/mastery", response_model=ApiResponse[MasteryListData])
def list_mastery(session: Session = Depends(get_db)) -> ApiResponse[MasteryListData]:
    student = StudentService(session).get_current()
    rows = session.execute(
        select(MasteryRecord, KnowledgePoint).join(KnowledgePoint, KnowledgePoint.id == MasteryRecord.knowledge_point_id)
        .where(MasteryRecord.student_id == student.id).order_by(MasteryRecord.score)
    ).all()
    items = [MasteryItem(
        id=record.id, knowledge_point_id=point.id, knowledge_point_name=point.name, category=point.category,
        score=record.score or 0, practice_count=record.practice_count, answer_count=record.answer_count,
        correct_count=record.correct_count, wrong_count=record.wrong_count,
    ) for record, point in rows]
    return ApiResponse(data=MasteryListData(items=items, total=len(items)))


@router.get("/learning-data/overview", response_model=ApiResponse[LearningOverviewData])
def learning_overview(session: Session = Depends(get_db)) -> ApiResponse[LearningOverviewData]:
    student = StudentService(session).get_current()
    now = datetime.now(timezone.utc)
    today_start = datetime.combine(now.date(), time.min, tzinfo=timezone.utc)
    week_start = today_start - timedelta(days=today_start.weekday())
    total, correct = session.execute(select(
        func.count(AnswerRecord.id), func.sum(AnswerRecord.is_correct.is_(True)),
    ).where(AnswerRecord.student_id == student.id, AnswerRecord.answer_status == "graded")).one()
    practices = list(session.scalars(select(PracticeSession).where(
        PracticeSession.student_id == student.id, PracticeSession.status == "finished"
    ).order_by(PracticeSession.finished_at.desc())))
    mastery_count = session.scalar(select(func.count(MasteryRecord.id)).where(
        MasteryRecord.student_id == student.id, MasteryRecord.score >= 80
    )) or 0
    knowledge_count = session.scalar(select(func.count(KnowledgePoint.id)).where(KnowledgePoint.status == "active")) or 0
    total_answers, correct_answers = int(total or 0), int(correct or 0)
    today_answers = session.scalar(select(func.count(AnswerRecord.id)).where(
        AnswerRecord.student_id == student.id,
        AnswerRecord.answer_status == "graded",
        AnswerRecord.graded_at >= today_start,
    )) or 0
    weekly_total, weekly_correct = session.execute(select(
        func.count(AnswerRecord.id), func.sum(AnswerRecord.is_correct.is_(True)),
    ).where(
        AnswerRecord.student_id == student.id,
        AnswerRecord.answer_status == "graded",
        AnswerRecord.graded_at >= week_start,
    )).one()
    weekly_answers = int(weekly_total or 0)
    weekly_accuracy = round(int(weekly_correct or 0) / weekly_answers * 100, 2) if weekly_answers else 0.0
    error_count = session.scalar(select(func.count(ErrorBook.id)).where(
        ErrorBook.student_id == student.id,
        ErrorBook.status.in_(("pending", "reviewing")),
    )) or 0
    return ApiResponse(data=LearningOverviewData(
        total_answers=total_answers,
        accuracy=round(correct_answers / total_answers * 100, 2) if total_answers else 0,
        learning_seconds=sum(item.duration_seconds or 0 for item in practices),
        mastered_count=int(mastery_count), knowledge_point_count=int(knowledge_count),
        recent_accuracies=[item.accuracy or 0 for item in reversed(practices[:7])],
        today_answers=int(today_answers), weekly_answers=weekly_answers,
        weekly_accuracy=weekly_accuracy, error_count=int(error_count),
        recent_practices=[RecentPracticeItem(
            id=item.id, title=item.title, difficulty=item.requested_difficulty,
            question_count=item.requested_question_count,
            accuracy=item.accuracy or 0, finished_at=item.finished_at,
        ) for item in practices[:5] if item.finished_at is not None],
    ))
