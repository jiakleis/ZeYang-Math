from datetime import datetime
from typing import Any, Literal

from pydantic import Field

from .common import SchemaBase

StudentGrade = Literal["初一", "初二", "初三"]
PracticeGradeScope = Literal["初一", "初二", "初三", "中考综合"]
QuestionType = Literal["choice", "fill", "calculation", "solution"]
Difficulty = Literal["easy", "medium", "hard"]


class StudentCreate(SchemaBase):
    nickname: str = Field(min_length=1, max_length=80)
    grade: StudentGrade
    learning_target: str | None = Field(default=None, max_length=255)
    daily_question_goal: int = Field(default=10, ge=0)
    avatar: str | None = Field(default=None, max_length=500)


class StudentUpdate(SchemaBase):
    nickname: str | None = Field(default=None, min_length=1, max_length=80)
    grade: StudentGrade | None = None
    learning_target: str | None = Field(default=None, max_length=255)
    daily_question_goal: int | None = Field(default=None, ge=0)
    avatar: str | None = Field(default=None, max_length=500)


class StudentRead(StudentCreate):
    id: str
    streak_days: int
    created_at: datetime
    updated_at: datetime


class CurrentStudentUpdate(StudentUpdate):
    pass


class KnowledgePointCreate(SchemaBase):
    id: str
    code: str
    name: str
    description: str | None = None
    subject: str = "数学"
    grades: list[PracticeGradeScope]
    exam_category: str
    category: str
    difficulty_level: int = Field(default=3, ge=1, le=5)
    exam_importance: int = Field(default=3, ge=1, le=5)
    prerequisite_ids: list[str] = Field(default_factory=list)
    related_knowledge_ids: list[str] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)
    common_mistakes: list[str] = Field(default_factory=list)
    supported_question_types: list[QuestionType] = Field(default_factory=list)
    ai_prompt_hint: str | None = None
    ai_restriction: str | None = None
    status: Literal["active", "inactive"] = "active"


class KnowledgePointRead(KnowledgePointCreate):
    created_at: datetime
    updated_at: datetime


class KnowledgePointListData(SchemaBase):
    items: list[KnowledgePointRead]
    total: int


class QuestionOption(SchemaBase):
    key: Literal["A", "B", "C", "D"]
    content: str


class ScoringCriterion(SchemaBase):
    id: str
    description: str
    score: float = Field(gt=0)
    required: bool = False


class QuestionCreate(SchemaBase):
    generation_batch_id: str | None = None
    grade_scope: PracticeGradeScope
    exam_category: str
    category: str
    topic: str
    knowledge_point_id: str
    knowledge_point_name: str
    question_type: QuestionType
    difficulty: Difficulty
    stem: str
    options: list[QuestionOption] | None = None
    standard_answer: str
    explanation: str
    scoring_criteria: list[ScoringCriterion] | None = None
    key_steps: list[str] = Field(default_factory=list)
    common_mistakes: list[str] = Field(default_factory=list)
    total_score: float = Field(gt=0)
    source_type: Literal["ai", "manual", "questionBank"]
    content_hash: str
    validation_status: Literal["pending", "valid", "invalid", "pendingReview"]
    prompt_version: str | None = None


class QuestionRead(QuestionCreate):
    id: str
    created_at: datetime
    updated_at: datetime


class PracticeSessionCreate(SchemaBase):
    student_id: str
    title: str
    mode: Literal["selfPractice", "weakTraining", "errorReview", "examComprehensive"]
    grade_scope: PracticeGradeScope
    exam_category: str | None = None
    knowledge_point_ids: list[str] = Field(default_factory=list)
    requested_question_types: list[QuestionType] = Field(default_factory=list)
    requested_difficulty: Difficulty
    requested_question_count: int = Field(gt=0)


class PracticeSessionRead(PracticeSessionCreate):
    id: str
    status: Literal["created", "inProgress", "submitted", "grading", "finished", "failed", "cancelled"]
    started_at: datetime | None = None
    submitted_at: datetime | None = None
    finished_at: datetime | None = None
    duration_seconds: int | None = None
    score: float | None = None
    total_score: float | None = None
    accuracy: float | None = None
    created_at: datetime
    updated_at: datetime


class PracticeCreateRequest(SchemaBase):
    grade: PracticeGradeScope
    knowledge_point_id: str
    difficulty: Difficulty
    question_count: int = Field(gt=0, le=20)
    question_types: list[QuestionType] = Field(default_factory=lambda: ["choice", "fill"])


class PracticeQuestionItem(SchemaBase):
    sequence: int
    question: QuestionRead


class PracticeDetail(SchemaBase):
    practice: PracticeSessionRead
    questions: list[PracticeQuestionItem]
    available_count: int | None = None
    adjustment_message: str | None = None


class PracticeAvailabilityData(SchemaBase):
    available_count: int = Field(ge=0)
    can_start: bool
    suggested_count: int = Field(ge=0, le=20)
    message: str


class PracticeRecommendationData(SchemaBase):
    knowledge_point_id: str
    difficulty: Difficulty
    question_types: list[QuestionType]
    question_count: int = Field(gt=0, le=20)
    available_count: int = Field(gt=0)


class PracticeQuestionCreate(SchemaBase):
    practice_id: str
    question_id: str
    sequence: int = Field(gt=0)


class PracticeQuestionRead(PracticeQuestionCreate):
    id: str
    created_at: datetime
    updated_at: datetime


class AnswerRecordCreate(SchemaBase):
    practice_id: str
    student_id: str
    question_id: str
    student_answer: str | None = None
    is_answered: bool = False
    max_score: float = Field(gt=0)
    time_used_seconds: int = Field(default=0, ge=0)
    marked_for_review: bool = False


class AnswerRecordRead(AnswerRecordCreate):
    id: str
    is_correct: bool | None = None
    score: float | None = None
    answer_status: str
    grading_method: str | None = None
    error_type: str | None = None
    ai_feedback: dict[str, Any] | None = None
    submitted_at: datetime | None = None
    graded_at: datetime | None = None
    created_at: datetime
    updated_at: datetime


class AnswerSaveRequest(SchemaBase):
    student_answer: str
    time_used_seconds: int = Field(default=0, ge=0)
    marked_for_review: bool = False


class PracticeSubmitData(SchemaBase):
    practice_id: str
    status: str
    graded_count: int
    pending_count: int


class ErrorBookCreate(SchemaBase):
    student_id: str
    question_id: str
    knowledge_point_id: str
    first_answer_record_id: str
    latest_answer_record_id: str
    error_type: str | None = None
    error_reason: str | None = None


class ErrorBookRead(ErrorBookCreate):
    id: str
    error_count: int
    review_count: int
    consecutive_correct_count: int
    status: Literal["pending", "reviewing", "mastered", "ignored"]
    first_error_at: datetime
    last_error_at: datetime
    last_reviewed_at: datetime | None = None
    mastered_at: datetime | None = None
    created_at: datetime
    updated_at: datetime


class MasteryRecordCreate(SchemaBase):
    student_id: str
    knowledge_point_id: str


class MasteryRecordRead(MasteryRecordCreate):
    id: str
    score: float | None = None
    status: Literal["insufficientData", "weak", "average", "mastered", "proficient"]
    practice_count: int
    answer_count: int
    correct_count: int
    wrong_count: int
    accuracy_score: float | None = None
    recent_performance_score: float | None = None
    error_performance_score: float | None = None
    stability_score: float | None = None
    last_practiced_at: datetime | None = None
    calculated_at: datetime | None = None
    algorithm_version: str
    created_at: datetime
    updated_at: datetime


class PracticeResultError(SchemaBase):
    question_id: str
    knowledge_point_id: str
    student_answer: str | None
    standard_answer: str


class PracticeResultData(SchemaBase):
    practice_id: str
    score: float
    total_score: float
    accuracy: float
    correct_count: int
    graded_count: int
    pending_count: int
    unanswered_question_ids: list[str]
    errors: list[PracticeResultError]


class ErrorBookItem(SchemaBase):
    id: str
    question_id: str
    title: str
    student_answer: str | None
    standard_answer: str
    error_reason: str | None
    knowledge_point_id: str
    knowledge_point_name: str
    status: str
    last_error_at: datetime
    review_count: int
    explanation: str
    key_steps: list[str]
    common_mistakes: list[str]


class ErrorBookListData(SchemaBase):
    items: list[ErrorBookItem]
    total: int


class MasteryItem(SchemaBase):
    id: str
    knowledge_point_id: str
    knowledge_point_name: str
    category: str
    score: float
    practice_count: int
    answer_count: int
    correct_count: int
    wrong_count: int


class MasteryListData(SchemaBase):
    items: list[MasteryItem]
    total: int


class RecentPracticeItem(SchemaBase):
    id: str
    title: str
    difficulty: str
    question_count: int
    accuracy: float
    finished_at: datetime


class LearningOverviewData(SchemaBase):
    total_answers: int
    accuracy: float
    learning_seconds: int
    mastered_count: int
    knowledge_point_count: int
    recent_accuracies: list[float]
    today_answers: int
    weekly_answers: int
    weekly_accuracy: float
    error_count: int
    recent_practices: list[RecentPracticeItem]


class AIStatusData(SchemaBase):
    enabled: bool
    provider: str
    model: str
    configured: bool


class AIHealthData(AIStatusData):
    healthy: bool
    latency_ms: int = 0
    reason: str | None = None
    trace_id: str | None = None
