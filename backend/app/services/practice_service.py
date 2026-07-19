from datetime import datetime, timezone
import re

from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from app.models import AnswerRecord, ErrorBook, KnowledgePoint, MasteryRecord, PracticeQuestion, PracticeSession, Question
from app.repositories import QuestionRepository
from app.schemas.entities import AnswerSaveRequest, PracticeCreateRequest
from app.services.student_service import StudentService


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def normalize_answer(value: str) -> str:
    return re.sub(r"\s+", "", value).strip().lower()


def mastery_status(score: float) -> str:
    if score < 60: return "weak"
    if score < 80: return "average"
    if score < 90: return "mastered"
    return "proficient"


class PracticeService:
    def __init__(self, session: Session) -> None:
        self.session = session

    def create_practice(self, request: PracticeCreateRequest) -> PracticeSession:
        student = StudentService(self.session).get_current()
        point = self.session.get(KnowledgePoint, request.knowledge_point_id)
        if point is None or request.grade not in point.grades:
            raise ValueError("知识点不存在或不适用于所选年级")
        questions = QuestionRepository(self.session).find_for_practice(
            knowledge_point_id=point.id,
            difficulty=request.difficulty,
            question_types=request.question_types,
            limit=request.question_count,
        )
        if not questions:
            raise ValueError("当前没有符合条件的练习题，请更换专题、题型或难度后再试")
        actual_count = len(questions)
        practice = PracticeSession(
            student_id=student.id,
            title=f"{point.name}本地练习",
            mode="selfPractice",
            grade_scope=request.grade,
            exam_category=point.exam_category,
            knowledge_point_ids=[point.id],
            requested_question_types=request.question_types,
            requested_difficulty=request.difficulty,
            requested_question_count=actual_count,
            status="created",
        )
        self.session.add(practice)
        self.session.flush()
        for sequence, question in enumerate(questions, start=1):
            self.session.add(PracticeQuestion(practice_id=practice.id, question_id=question.id, sequence=sequence))
            self.session.add(AnswerRecord(
                practice_id=practice.id,
                student_id=student.id,
                question_id=question.id,
                max_score=question.total_score,
            ))
        self.session.commit()
        return practice

    def available_count(self, *, knowledge_point_id: str, difficulty: str, question_types: list[str]) -> int:
        if not question_types:
            return 0
        return QuestionRepository(self.session).count_for_practice(
            knowledge_point_id=knowledge_point_id,
            difficulty=difficulty,
            question_types=question_types,
        )

    def recommend(self, grade: str) -> tuple[str, str, list[str], int, int]:
        points = list(self.session.scalars(select(KnowledgePoint).where(KnowledgePoint.status == "active")))
        points = [point for point in points if grade in point.grades]
        best: tuple[str, str, list[str], int] | None = None
        for difficulty in ("medium", "easy", "hard"):
            for point in points:
                types = [item for item in ("choice", "fill") if item in point.supported_question_types]
                if not types:
                    types = list(point.supported_question_types)
                count = self.available_count(
                    knowledge_point_id=point.id,
                    difficulty=difficulty,
                    question_types=types,
                )
                if count and (best is None or count > best[3]):
                    best = (point.id, difficulty, types, count)
            if best is not None and best[3] >= 5:
                break
        if best is None:
            raise LookupError("当前暂时没有可开始的练习，请稍后再试")
        point_id, difficulty, types, available = best
        return point_id, difficulty, types, min(5, available), available

    def get_practice(self, practice_id: str) -> PracticeSession | None:
        return self.session.get(PracticeSession, practice_id)

    def get_practice_questions(self, practice_id: str) -> list[tuple[PracticeQuestion, Question]]:
        statement = (
            select(PracticeQuestion, Question)
            .join(Question, Question.id == PracticeQuestion.question_id)
            .where(PracticeQuestion.practice_id == practice_id)
            .order_by(PracticeQuestion.sequence)
        )
        return list(self.session.execute(statement).tuples())

    def save_answer(self, practice_id: str, question_id: str, request: AnswerSaveRequest) -> AnswerRecord:
        practice = self.get_practice(practice_id)
        if practice is None:
            raise LookupError("练习不存在")
        if practice.status == "finished":
            raise ValueError("练习已经提交")
        answer = self.session.scalar(select(AnswerRecord).where(
            AnswerRecord.practice_id == practice_id,
            AnswerRecord.question_id == question_id,
        ))
        if answer is None:
            raise LookupError("题目不属于当前练习")
        answer.student_answer = request.student_answer
        answer.is_answered = bool(request.student_answer.strip())
        answer.time_used_seconds = request.time_used_seconds
        answer.marked_for_review = request.marked_for_review
        answer.answer_status = "answered" if answer.is_answered else "unanswered"
        if practice.status == "created":
            practice.status = "inProgress"
            practice.started_at = utc_now()
        self.session.commit()
        return answer

    def submit_practice(self, practice_id: str) -> tuple[PracticeSession, int, int]:
        practice = self.get_practice(practice_id)
        if practice is None:
            raise LookupError("练习不存在")
        answers = list(self.session.scalars(select(AnswerRecord).where(AnswerRecord.practice_id == practice_id)))
        graded_count = 0
        pending_count = 0
        correct_count = 0
        score = 0.0
        total_score = 0.0
        touched_knowledge: set[str] = set()
        for answer in answers:
            question = self.session.get(Question, answer.question_id)
            if question is None:
                continue
            total_score += question.total_score
            if question.question_type not in {"choice", "fill"}:
                if answer.is_answered:
                    answer.answer_status = "submitted"
                    answer.submitted_at = utc_now()
                    pending_count += 1
                continue
            if not answer.is_answered:
                answer.answer_status = "unanswered"
                answer.is_correct = None
                answer.score = None
                answer.grading_method = None
                continue
            touched_knowledge.add(question.knowledge_point_id)
            answer.is_correct = normalize_answer(answer.student_answer or "") == normalize_answer(question.standard_answer)
            answer.score = question.total_score if answer.is_correct else 0.0
            answer.grading_method = "rule"
            answer.answer_status = "graded"
            answer.submitted_at = utc_now()
            answer.graded_at = utc_now()
            graded_count += 1
            if answer.is_correct:
                correct_count += 1
                score += answer.score
            else:
                self._upsert_error(answer, question)
        practice.submitted_at = utc_now()
        practice.finished_at = utc_now()
        practice.status = "finished"
        practice.score = score
        practice.total_score = total_score
        practice.accuracy = round(correct_count / graded_count * 100, 2) if graded_count else 0.0
        if practice.started_at is not None:
            started = practice.started_at
            if started.tzinfo is None:
                started = started.replace(tzinfo=timezone.utc)
            practice.duration_seconds = max(0, int((practice.finished_at - started).total_seconds()))
        for knowledge_point_id in touched_knowledge:
            self._update_mastery(practice.student_id, knowledge_point_id)
        self.session.commit()
        return practice, graded_count, pending_count

    def _upsert_error(self, answer: AnswerRecord, question: Question) -> None:
        error = self.session.scalar(select(ErrorBook).where(
            ErrorBook.student_id == answer.student_id,
            ErrorBook.question_id == question.id,
        ))
        if error is None:
            self.session.add(ErrorBook(
                student_id=answer.student_id,
                question_id=question.id,
                knowledge_point_id=question.knowledge_point_id,
                first_answer_record_id=answer.id,
                latest_answer_record_id=answer.id,
                error_reason="客观题答案错误",
                error_count=1,
                status="pending",
            ))
        else:
            error.latest_answer_record_id = answer.id
            error.error_count += 1
            error.last_error_at = utc_now()
            error.status = "pending"

    def _update_mastery(self, student_id: str, knowledge_point_id: str) -> None:
        totals = self.session.execute(
            select(
                func.count(AnswerRecord.id),
                func.sum(case((AnswerRecord.is_correct.is_(True), 1), else_=0)),
            )
            .join(Question, Question.id == AnswerRecord.question_id)
            .where(
                AnswerRecord.student_id == student_id,
                Question.knowledge_point_id == knowledge_point_id,
                AnswerRecord.answer_status == "graded",
            )
        ).one()
        answer_count = int(totals[0] or 0)
        correct_count = int(totals[1] or 0)
        score = round(correct_count / answer_count * 100, 2) if answer_count else 0.0
        mastery = self.session.scalar(select(MasteryRecord).where(
            MasteryRecord.student_id == student_id,
            MasteryRecord.knowledge_point_id == knowledge_point_id,
        ))
        values = {
            "score": score,
            "status": mastery_status(score),
            "practice_count": 1 if mastery is None else mastery.practice_count + 1,
            "answer_count": answer_count,
            "correct_count": correct_count,
            "wrong_count": answer_count - correct_count,
            "accuracy_score": score,
            "recent_performance_score": score,
            "last_practiced_at": utc_now(),
            "calculated_at": utc_now(),
            "algorithm_version": "accuracy_v1",
        }
        if mastery is None:
            self.session.add(MasteryRecord(student_id=student_id, knowledge_point_id=knowledge_point_id, **values))
        else:
            for field, value in values.items(): setattr(mastery, field, value)

    def result(self, practice_id: str) -> tuple[PracticeSession, list[AnswerRecord], list[Question]]:
        practice = self.get_practice(practice_id)
        if practice is None:
            raise LookupError("练习不存在")
        answers = list(self.session.scalars(select(AnswerRecord).where(AnswerRecord.practice_id == practice_id)))
        questions = [self.session.get(Question, answer.question_id) for answer in answers]
        return practice, answers, [question for question in questions if question is not None]
