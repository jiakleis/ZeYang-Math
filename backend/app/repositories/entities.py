from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.models import AIGenerationBatch, AnswerRecord, ErrorBook, KnowledgePoint, MasteryRecord, PracticeQuestion, PracticeSession, Question, Student
from .base import BaseRepository


class StudentRepository(BaseRepository[Student]):
    def __init__(self, session: Session) -> None: super().__init__(session, Student)
class KnowledgePointRepository(BaseRepository[KnowledgePoint]):
    def __init__(self, session: Session) -> None: super().__init__(session, KnowledgePoint)

    def get_by_code(self, code: str) -> KnowledgePoint | None:
        return self.session.scalar(select(KnowledgePoint).where(KnowledgePoint.code == code))

    def query(self, *, grade: str | None = None, exam_category: str | None = None) -> list[KnowledgePoint]:
        statement = select(KnowledgePoint).where(KnowledgePoint.status == "active").order_by(
            KnowledgePoint.exam_category, KnowledgePoint.category, KnowledgePoint.code
        )
        if exam_category:
            statement = statement.where(KnowledgePoint.exam_category == exam_category)
        points = list(self.session.scalars(statement))
        return [point for point in points if grade is None or grade in point.grades]
class QuestionRepository(BaseRepository[Question]):
    def __init__(self, session: Session) -> None: super().__init__(session, Question)

    def find_for_practice(self, *, knowledge_point_id: str, difficulty: str, question_types: list[str], limit: int) -> list[Question]:
        fake_batch_ids = select(AIGenerationBatch.id).where(AIGenerationBatch.provider == "fake")
        statement = (
            select(Question)
            .where(
                Question.knowledge_point_id == knowledge_point_id,
                Question.difficulty == difficulty,
                Question.question_type.in_(question_types),
                Question.validation_status == "valid",
                or_(Question.generation_batch_id.is_(None), ~Question.generation_batch_id.in_(fake_batch_ids)),
            )
            .order_by(Question.id)
            .limit(limit)
        )
        return list(self.session.scalars(statement))

    def count_for_practice(self, *, knowledge_point_id: str, difficulty: str, question_types: list[str]) -> int:
        fake_batch_ids = select(AIGenerationBatch.id).where(AIGenerationBatch.provider == "fake")
        statement = select(func.count(Question.id)).where(
            Question.knowledge_point_id == knowledge_point_id,
            Question.difficulty == difficulty,
            Question.question_type.in_(question_types),
            Question.validation_status == "valid",
            or_(Question.generation_batch_id.is_(None), ~Question.generation_batch_id.in_(fake_batch_ids)),
        )
        return int(self.session.scalar(statement) or 0)

    def get_by_content_hash(self, content_hash: str) -> Question | None:
        return self.session.scalar(select(Question).where(Question.content_hash == content_hash))
class PracticeSessionRepository(BaseRepository[PracticeSession]):
    def __init__(self, session: Session) -> None: super().__init__(session, PracticeSession)
class PracticeQuestionRepository(BaseRepository[PracticeQuestion]):
    def __init__(self, session: Session) -> None: super().__init__(session, PracticeQuestion)
class AnswerRecordRepository(BaseRepository[AnswerRecord]):
    def __init__(self, session: Session) -> None: super().__init__(session, AnswerRecord)
class ErrorBookRepository(BaseRepository[ErrorBook]):
    def __init__(self, session: Session) -> None: super().__init__(session, ErrorBook)
class MasteryRecordRepository(BaseRepository[MasteryRecord]):
    def __init__(self, session: Session) -> None: super().__init__(session, MasteryRecord)
