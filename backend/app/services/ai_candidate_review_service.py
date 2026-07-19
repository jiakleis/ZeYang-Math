from sqlalchemy.orm import Session

from app.models import AICandidateQuestion

from .ai_candidate_service import AICandidateService


class AICandidateReviewService:
    def __init__(self, session: Session) -> None:
        self.candidates = AICandidateService(session)

    def approve(self, candidate_id: str, reviewer_id: str, comment: str | None = None) -> AICandidateQuestion:
        return self.candidates.approve(candidate_id, reviewer_id, comment)

    def reject(self, candidate_id: str, reviewer_id: str, comment: str | None = None) -> AICandidateQuestion:
        return self.candidates.reject(candidate_id, reviewer_id, comment)
