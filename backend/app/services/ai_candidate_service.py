from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.ai.generation_models import GenerateQuestionsCommand, QuestionGenerationResult
from app.models import AICandidateQuestion
from app.repositories import AICandidateQuestionRepository


class AICandidateService:
    def __init__(self, session: Session) -> None:
        self.session = session
        self.repository = AICandidateQuestionRepository(session)

    def create_candidates(
        self,
        result: QuestionGenerationResult,
        command: GenerateQuestionsCommand,
    ) -> list[AICandidateQuestion]:
        created: list[AICandidateQuestion] = []
        for item in result.candidates:
            candidate = item.candidate
            validation = item.validation_result
            existing = self.repository.get(candidate.candidate_id)
            if existing is not None:
                created.append(existing)
                continue
            valid = validation.valid
            created.append(self.repository.create({
                "id": candidate.candidate_id,
                "generation_batch_id": result.batch_id,
                "knowledge_point_id": command.knowledge_point_id,
                "question_type": candidate.question_type,
                "difficulty": candidate.difficulty,
                "stem": candidate.stem,
                "options": [option.model_dump() for option in candidate.options] if candidate.options else None,
                "standard_answer": candidate.standard_answer,
                "explanation": candidate.explanation,
                "scoring_criteria": [criterion.model_dump() for criterion in candidate.scoring_criteria] if candidate.scoring_criteria else None,
                "key_steps": list(candidate.key_steps),
                "common_mistakes": list(candidate.common_mistakes),
                "total_score": candidate.total_score,
                "validation_status": "valid" if valid else "invalid",
                "quality_score": validation.quality_score,
                "validation_issues": [issue.model_dump() for issue in validation.issues],
                "candidate_status": "review_pending" if valid else "rejected",
                "prompt_version": command.prompt_version,
            }))
        self.session.commit()
        return created

    def get(self, candidate_id: str) -> AICandidateQuestion | None:
        return self.repository.get(candidate_id)

    def list(self, status: str | None = None) -> list[AICandidateQuestion]:
        return self.repository.list_by_status(status)

    def move_to_review_pending(self, candidate_id: str) -> AICandidateQuestion:
        candidate = self._require(candidate_id)
        if candidate.candidate_status != "validated" or candidate.validation_status != "valid":
            raise ValueError("AI_CANDIDATE_INVALID_STATE_TRANSITION")
        self.repository.update(candidate, {"candidate_status": "review_pending"})
        self.session.commit()
        return candidate

    def approve(self, candidate_id: str, reviewer_id: str, comment: str | None = None) -> AICandidateQuestion:
        candidate = self._require(candidate_id)
        if candidate.candidate_status != "review_pending" or candidate.validation_status != "valid":
            raise ValueError("AI_CANDIDATE_CANNOT_APPROVE")
        self.repository.update(candidate, {
            "candidate_status": "approved",
            "reviewer_id": self._require_reviewer(reviewer_id),
            "review_comment": comment,
            "reviewed_at": datetime.now(timezone.utc),
        })
        self.session.commit()
        return candidate

    def reject(self, candidate_id: str, reviewer_id: str, comment: str | None = None) -> AICandidateQuestion:
        candidate = self._require(candidate_id)
        if candidate.candidate_status != "review_pending":
            raise ValueError("AI_CANDIDATE_CANNOT_REJECT")
        self.repository.update(candidate, {
            "candidate_status": "rejected",
            "reviewer_id": self._require_reviewer(reviewer_id),
            "review_comment": comment,
            "reviewed_at": datetime.now(timezone.utc),
        })
        self.session.commit()
        return candidate

    def archive(self, candidate_id: str) -> AICandidateQuestion:
        candidate = self._require(candidate_id)
        if candidate.candidate_status not in {"rejected", "published"}:
            raise ValueError("AI_CANDIDATE_CANNOT_ARCHIVE")
        self.repository.update(candidate, {"candidate_status": "archived"})
        self.session.commit()
        return candidate

    def _require(self, candidate_id: str) -> AICandidateQuestion:
        candidate = self.repository.get(candidate_id)
        if candidate is None:
            raise LookupError("AI_CANDIDATE_NOT_FOUND")
        return candidate

    @staticmethod
    def _require_reviewer(reviewer_id: str) -> str:
        reviewer_id = reviewer_id.strip()
        if not reviewer_id:
            raise ValueError("AI_REVIEWER_REQUIRED")
        return reviewer_id
