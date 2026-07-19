from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import AICandidateQuestion

from .base import BaseRepository


class AICandidateQuestionRepository(BaseRepository[AICandidateQuestion]):
    def __init__(self, session: Session) -> None:
        super().__init__(session, AICandidateQuestion)

    def list_by_status(self, status: str | None = None) -> list[AICandidateQuestion]:
        statement = select(AICandidateQuestion).order_by(AICandidateQuestion.created_at.desc())
        if status is not None:
            statement = statement.where(AICandidateQuestion.candidate_status == status)
        return list(self.session.scalars(statement))

    def find_by_batch(self, batch_id: str) -> list[AICandidateQuestion]:
        return list(self.session.scalars(
            select(AICandidateQuestion)
            .where(AICandidateQuestion.generation_batch_id == batch_id)
            .order_by(AICandidateQuestion.created_at)
        ))

    def mark_published(self, candidate: AICandidateQuestion, question_id: str, published_at) -> None:
        self.update(candidate, {
            "candidate_status": "published",
            "published_question_id": question_id,
            "published_at": published_at,
        })
