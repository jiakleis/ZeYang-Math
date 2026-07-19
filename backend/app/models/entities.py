from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from sqlalchemy import Boolean, CheckConstraint, DateTime, Float, ForeignKey, Integer, JSON, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


def new_id() -> str:
    return str(uuid4())


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False)


class Student(TimestampMixin, Base):
    __tablename__ = "students"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    nickname: Mapped[str] = mapped_column(String(80), nullable=False)
    grade: Mapped[str] = mapped_column(String(16), nullable=False)
    learning_target: Mapped[str | None] = mapped_column(String(255))
    daily_question_goal: Mapped[int] = mapped_column(Integer, default=10, nullable=False)
    avatar: Mapped[str | None] = mapped_column(String(500))
    streak_days: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    __table_args__ = (
        CheckConstraint("grade IN ('初一','初二','初三')", name="ck_students_grade"),
        CheckConstraint("daily_question_goal >= 0", name="ck_students_daily_goal"),
        CheckConstraint("streak_days >= 0", name="ck_students_streak"),
    )


class KnowledgePoint(TimestampMixin, Base):
    __tablename__ = "knowledge_points"
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    code: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    subject: Mapped[str] = mapped_column(String(32), default="数学", nullable=False)
    grades: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    exam_category: Mapped[str] = mapped_column(String(80), nullable=False)
    category: Mapped[str] = mapped_column(String(100), nullable=False)
    difficulty_level: Mapped[int] = mapped_column(Integer, default=3, nullable=False)
    exam_importance: Mapped[int] = mapped_column(Integer, default=3, nullable=False)
    prerequisite_ids: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    related_knowledge_ids: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    tags: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    common_mistakes: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    supported_question_types: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    ai_prompt_hint: Mapped[str | None] = mapped_column(Text)
    ai_restriction: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(16), default="active", nullable=False)
    __table_args__ = (
        CheckConstraint("difficulty_level BETWEEN 1 AND 5", name="ck_knowledge_difficulty"),
        CheckConstraint("exam_importance BETWEEN 1 AND 5", name="ck_knowledge_importance"),
        CheckConstraint("status IN ('active','inactive')", name="ck_knowledge_status"),
        UniqueConstraint("exam_category", "category", "name", name="uq_knowledge_taxonomy_name"),
    )


class Question(TimestampMixin, Base):
    __tablename__ = "questions"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    generation_batch_id: Mapped[str | None] = mapped_column(String(36), index=True)
    grade_scope: Mapped[str] = mapped_column(String(16), nullable=False)
    exam_category: Mapped[str] = mapped_column(String(80), nullable=False)
    category: Mapped[str] = mapped_column(String(100), nullable=False)
    topic: Mapped[str] = mapped_column(String(120), nullable=False)
    knowledge_point_id: Mapped[str] = mapped_column(ForeignKey("knowledge_points.id"), index=True, nullable=False)
    knowledge_point_name: Mapped[str] = mapped_column(String(120), nullable=False)
    question_type: Mapped[str] = mapped_column(String(24), nullable=False)
    difficulty: Mapped[str] = mapped_column(String(16), nullable=False)
    stem: Mapped[str] = mapped_column(Text, nullable=False)
    options: Mapped[list[dict[str, str]] | None] = mapped_column(JSON)
    standard_answer: Mapped[str] = mapped_column(Text, nullable=False)
    explanation: Mapped[str] = mapped_column(Text, nullable=False)
    scoring_criteria: Mapped[list[dict[str, Any]] | None] = mapped_column(JSON)
    key_steps: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    common_mistakes: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    total_score: Mapped[float] = mapped_column(Float, nullable=False)
    source_type: Mapped[str] = mapped_column(String(24), nullable=False)
    content_hash: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    validation_status: Mapped[str] = mapped_column(String(24), nullable=False)
    prompt_version: Mapped[str | None] = mapped_column(String(80))
    knowledge_point: Mapped[KnowledgePoint] = relationship()
    __table_args__ = (
        CheckConstraint("grade_scope IN ('初一','初二','初三','中考综合')", name="ck_questions_grade"),
        CheckConstraint("question_type IN ('choice','fill','calculation','solution')", name="ck_questions_type"),
        CheckConstraint("difficulty IN ('easy','medium','hard')", name="ck_questions_difficulty"),
        CheckConstraint("source_type IN ('ai','manual','questionBank')", name="ck_questions_source"),
        CheckConstraint("validation_status IN ('pending','valid','invalid','pendingReview')", name="ck_questions_validation"),
        CheckConstraint("total_score > 0", name="ck_questions_score"),
    )


class PracticeSession(TimestampMixin, Base):
    __tablename__ = "practice_sessions"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    student_id: Mapped[str] = mapped_column(ForeignKey("students.id"), index=True, nullable=False)
    title: Mapped[str] = mapped_column(String(180), nullable=False)
    mode: Mapped[str] = mapped_column(String(32), nullable=False)
    grade_scope: Mapped[str] = mapped_column(String(16), nullable=False)
    exam_category: Mapped[str | None] = mapped_column(String(80))
    knowledge_point_ids: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    requested_question_types: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    requested_difficulty: Mapped[str] = mapped_column(String(16), nullable=False)
    requested_question_count: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(String(24), default="created", nullable=False)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    duration_seconds: Mapped[int | None] = mapped_column(Integer)
    score: Mapped[float | None] = mapped_column(Float)
    total_score: Mapped[float | None] = mapped_column(Float)
    accuracy: Mapped[float | None] = mapped_column(Float)
    student: Mapped[Student] = relationship()
    questions: Mapped[list["PracticeQuestion"]] = relationship(back_populates="practice", cascade="all, delete-orphan")
    __table_args__ = (
        CheckConstraint("mode IN ('selfPractice','weakTraining','errorReview','examComprehensive')", name="ck_practice_mode"),
        CheckConstraint("grade_scope IN ('初一','初二','初三','中考综合')", name="ck_practice_grade"),
        CheckConstraint("requested_difficulty IN ('easy','medium','hard')", name="ck_practice_difficulty"),
        CheckConstraint("requested_question_count > 0", name="ck_practice_count"),
        CheckConstraint("status IN ('created','inProgress','submitted','grading','finished','failed','cancelled')", name="ck_practice_status"),
    )


class PracticeQuestion(TimestampMixin, Base):
    __tablename__ = "practice_questions"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    practice_id: Mapped[str] = mapped_column(ForeignKey("practice_sessions.id", ondelete="CASCADE"), index=True, nullable=False)
    question_id: Mapped[str] = mapped_column(ForeignKey("questions.id"), index=True, nullable=False)
    sequence: Mapped[int] = mapped_column(Integer, nullable=False)
    practice: Mapped[PracticeSession] = relationship(back_populates="questions")
    question: Mapped[Question] = relationship()
    __table_args__ = (
        UniqueConstraint("practice_id", "question_id", name="uq_practice_question"),
        UniqueConstraint("practice_id", "sequence", name="uq_practice_sequence"),
        CheckConstraint("sequence > 0", name="ck_practice_sequence"),
    )


class AnswerRecord(TimestampMixin, Base):
    __tablename__ = "answer_records"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    practice_id: Mapped[str] = mapped_column(ForeignKey("practice_sessions.id", ondelete="CASCADE"), index=True, nullable=False)
    student_id: Mapped[str] = mapped_column(ForeignKey("students.id"), index=True, nullable=False)
    question_id: Mapped[str] = mapped_column(ForeignKey("questions.id"), index=True, nullable=False)
    student_answer: Mapped[str | None] = mapped_column(Text)
    is_answered: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_correct: Mapped[bool | None] = mapped_column(Boolean)
    score: Mapped[float | None] = mapped_column(Float)
    max_score: Mapped[float] = mapped_column(Float, nullable=False)
    time_used_seconds: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    answer_status: Mapped[str] = mapped_column(String(24), default="unanswered", nullable=False)
    marked_for_review: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    grading_method: Mapped[str | None] = mapped_column(String(16))
    error_type: Mapped[str | None] = mapped_column(String(32))
    ai_feedback: Mapped[dict[str, Any] | None] = mapped_column(JSON)
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    graded_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    __table_args__ = (
        UniqueConstraint("practice_id", "question_id", name="uq_answer_practice_question"),
        CheckConstraint("max_score > 0", name="ck_answer_max_score"),
        CheckConstraint("time_used_seconds >= 0", name="ck_answer_time"),
        CheckConstraint("answer_status IN ('unanswered','answered','submitted','grading','graded','gradingFailed')", name="ck_answer_status"),
    )


class ErrorBook(TimestampMixin, Base):
    __tablename__ = "error_book"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    student_id: Mapped[str] = mapped_column(ForeignKey("students.id"), index=True, nullable=False)
    question_id: Mapped[str] = mapped_column(ForeignKey("questions.id"), index=True, nullable=False)
    knowledge_point_id: Mapped[str] = mapped_column(ForeignKey("knowledge_points.id"), index=True, nullable=False)
    first_answer_record_id: Mapped[str] = mapped_column(ForeignKey("answer_records.id"), nullable=False)
    latest_answer_record_id: Mapped[str] = mapped_column(ForeignKey("answer_records.id"), nullable=False)
    error_type: Mapped[str | None] = mapped_column(String(32))
    error_reason: Mapped[str | None] = mapped_column(Text)
    error_count: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    review_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    consecutive_correct_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    status: Mapped[str] = mapped_column(String(16), default="pending", nullable=False)
    first_error_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    last_error_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    last_reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    mastered_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    __table_args__ = (
        UniqueConstraint("student_id", "question_id", name="uq_error_student_question"),
        CheckConstraint("error_count >= 1", name="ck_error_count"),
        CheckConstraint("review_count >= 0", name="ck_error_review_count"),
        CheckConstraint("consecutive_correct_count >= 0", name="ck_error_consecutive"),
        CheckConstraint("status IN ('pending','reviewing','mastered','ignored')", name="ck_error_status"),
    )


class MasteryRecord(TimestampMixin, Base):
    __tablename__ = "mastery_records"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    student_id: Mapped[str] = mapped_column(ForeignKey("students.id"), index=True, nullable=False)
    knowledge_point_id: Mapped[str] = mapped_column(ForeignKey("knowledge_points.id"), index=True, nullable=False)
    score: Mapped[float | None] = mapped_column(Float)
    status: Mapped[str] = mapped_column(String(24), default="insufficientData", nullable=False)
    practice_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    answer_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    correct_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    wrong_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    accuracy_score: Mapped[float | None] = mapped_column(Float)
    recent_performance_score: Mapped[float | None] = mapped_column(Float)
    error_performance_score: Mapped[float | None] = mapped_column(Float)
    stability_score: Mapped[float | None] = mapped_column(Float)
    last_practiced_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    calculated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    algorithm_version: Mapped[str] = mapped_column(String(40), default="mastery_v1", nullable=False)
    __table_args__ = (
        UniqueConstraint("student_id", "knowledge_point_id", name="uq_mastery_student_knowledge"),
        CheckConstraint("score IS NULL OR score BETWEEN 0 AND 100", name="ck_mastery_score"),
        CheckConstraint("status IN ('insufficientData','weak','average','mastered','proficient')", name="ck_mastery_status"),
        CheckConstraint("practice_count >= 0 AND answer_count >= 0 AND correct_count >= 0 AND wrong_count >= 0", name="ck_mastery_counts"),
    )


class AIGenerationBatch(TimestampMixin, Base):
    __tablename__ = "ai_generation_batches"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    student_id: Mapped[str | None] = mapped_column(ForeignKey("students.id"), index=True)
    practice_id: Mapped[str | None] = mapped_column(ForeignKey("practice_sessions.id"), index=True)
    operation: Mapped[str] = mapped_column(String(40), index=True, nullable=False)
    provider: Mapped[str] = mapped_column(String(40), nullable=False)
    model: Mapped[str] = mapped_column(String(100), nullable=False)
    prompt_version: Mapped[str | None] = mapped_column(String(80))
    status: Mapped[str] = mapped_column(String(32), index=True, default="created", nullable=False)
    requested_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    generated_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    valid_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    invalid_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    failure_code: Mapped[str | None] = mapped_column(String(80))
    failure_message: Mapped[str | None] = mapped_column(Text)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    __table_args__ = (
        CheckConstraint("status IN ('created','running','succeeded','partiallySucceeded','failed','cancelled')", name="ck_ai_batch_status"),
        CheckConstraint("requested_count >= 0 AND generated_count >= 0 AND valid_count >= 0 AND invalid_count >= 0", name="ck_ai_batch_counts"),
    )


class AILog(TimestampMixin, Base):
    __tablename__ = "ai_logs"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    trace_id: Mapped[str] = mapped_column(String(36), index=True, nullable=False)
    generation_batch_id: Mapped[str | None] = mapped_column(ForeignKey("ai_generation_batches.id"), index=True)
    operation: Mapped[str] = mapped_column(String(40), index=True, nullable=False)
    provider: Mapped[str] = mapped_column(String(40), nullable=False)
    model: Mapped[str] = mapped_column(String(100), nullable=False)
    prompt_version: Mapped[str | None] = mapped_column(String(80))
    status: Mapped[str] = mapped_column(String(32), index=True, nullable=False)
    attempt: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    latency_ms: Mapped[int | None] = mapped_column(Integer)
    input_tokens: Mapped[int | None] = mapped_column(Integer)
    output_tokens: Mapped[int | None] = mapped_column(Integer)
    total_tokens: Mapped[int | None] = mapped_column(Integer)
    requested_count: Mapped[int | None] = mapped_column(Integer)
    returned_count: Mapped[int | None] = mapped_column(Integer)
    valid_count: Mapped[int | None] = mapped_column(Integer)
    invalid_count: Mapped[int | None] = mapped_column(Integer)
    error_code: Mapped[str | None] = mapped_column(String(80))
    error_message: Mapped[str | None] = mapped_column(Text)
    request_hash: Mapped[str | None] = mapped_column(String(64))
    response_hash: Mapped[str | None] = mapped_column(String(64))
    provider_request_id: Mapped[str | None] = mapped_column(String(120))
    __table_args__ = (
        CheckConstraint("attempt >= 1", name="ck_ai_log_attempt"),
        CheckConstraint("latency_ms IS NULL OR latency_ms >= 0", name="ck_ai_log_latency"),
        CheckConstraint("input_tokens IS NULL OR input_tokens >= 0", name="ck_ai_log_input_tokens"),
        CheckConstraint("output_tokens IS NULL OR output_tokens >= 0", name="ck_ai_log_output_tokens"),
        CheckConstraint("total_tokens IS NULL OR total_tokens >= 0", name="ck_ai_log_total_tokens"),
        CheckConstraint("status IN ('started','succeeded','partiallySucceeded','failed','timeout','validationFailed')", name="ck_ai_log_status"),
    )


class AICandidateQuestion(TimestampMixin, Base):
    __tablename__ = "ai_candidate_questions"
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    generation_batch_id: Mapped[str] = mapped_column(ForeignKey("ai_generation_batches.id"), index=True, nullable=False)
    knowledge_point_id: Mapped[str] = mapped_column(ForeignKey("knowledge_points.id"), index=True, nullable=False)
    question_type: Mapped[str] = mapped_column(String(24), nullable=False)
    difficulty: Mapped[str] = mapped_column(String(16), nullable=False)
    stem: Mapped[str] = mapped_column(Text, nullable=False)
    options: Mapped[list[dict[str, str]] | None] = mapped_column(JSON)
    standard_answer: Mapped[str] = mapped_column(Text, nullable=False)
    explanation: Mapped[str] = mapped_column(Text, nullable=False)
    scoring_criteria: Mapped[list[dict[str, Any]] | None] = mapped_column(JSON)
    key_steps: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    common_mistakes: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    total_score: Mapped[float] = mapped_column(Float, nullable=False)
    validation_status: Mapped[str] = mapped_column(String(16), nullable=False)
    quality_score: Mapped[int] = mapped_column(Integer, nullable=False)
    validation_issues: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list, nullable=False)
    candidate_status: Mapped[str] = mapped_column(String(24), index=True, nullable=False)
    reviewer_id: Mapped[str | None] = mapped_column(String(80))
    review_comment: Mapped[str | None] = mapped_column(Text)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    published_question_id: Mapped[str | None] = mapped_column(ForeignKey("questions.id"), unique=True)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    content_hash: Mapped[str | None] = mapped_column(String(64), index=True)
    prompt_version: Mapped[str | None] = mapped_column(String(80))
    __table_args__ = (
        CheckConstraint("question_type IN ('choice','fill','calculation','solution')", name="ck_ai_candidate_type"),
        CheckConstraint("difficulty IN ('easy','medium','hard')", name="ck_ai_candidate_difficulty"),
        CheckConstraint("validation_status IN ('pending','valid','invalid')", name="ck_ai_candidate_validation"),
        CheckConstraint("quality_score BETWEEN 0 AND 100", name="ck_ai_candidate_quality"),
        CheckConstraint("candidate_status IN ('generated','validating','validated','review_pending','approved','published','rejected','archived')", name="ck_ai_candidate_status"),
        CheckConstraint("total_score > 0", name="ck_ai_candidate_score"),
    )
