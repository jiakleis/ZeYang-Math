from hashlib import sha256
import json
import re
import unicodedata
from datetime import datetime, timezone

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.ai.schemas import CandidateQuestion
from app.ai.validators import CandidateValidationService, QuestionGenerationContext
from app.models import AICandidateQuestion, KnowledgePoint, Question
from app.repositories import AICandidateQuestionRepository, QuestionRepository

from .mappers import CandidateToQuestionMapper


def normalize_question_text(value: str) -> str:
    return re.sub(r"\s+", "", unicodedata.normalize("NFKC", value).casefold())


def calculate_candidate_content_hash(candidate: AICandidateQuestion) -> str:
    options = sorted(
        [
            {
                "key": normalize_question_text(str(item.get("key", ""))),
                "content": normalize_question_text(str(item.get("content", ""))),
            }
            for item in (candidate.options or [])
        ],
        key=lambda item: item["key"],
    )
    canonical = json.dumps({
        "knowledge_point_id": candidate.knowledge_point_id,
        "question_type": candidate.question_type,
        "stem": normalize_question_text(candidate.stem),
        "options": options,
        "answer": normalize_question_text(candidate.standard_answer),
    }, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return sha256(canonical.encode("utf-8")).hexdigest()


class AICandidatePublishService:
    def __init__(self, session: Session) -> None:
        self.session = session
        self.candidates = AICandidateQuestionRepository(session)
        self.questions = QuestionRepository(session)
        self.validator = CandidateValidationService()

    def publish(self, candidate_id: str) -> Question:
        candidate = self.candidates.get(candidate_id)
        if candidate is None:
            raise LookupError("AI_CANDIDATE_NOT_FOUND")
        if candidate.candidate_status == "published" and candidate.published_question_id:
            existing = self.questions.get(candidate.published_question_id)
            if existing is None:
                raise RuntimeError("AI_CANDIDATE_PUBLISHED_QUESTION_MISSING")
            return existing
        if candidate.candidate_status != "approved" or candidate.validation_status != "valid":
            raise ValueError("AI_CANDIDATE_CANNOT_PUBLISH")
        if candidate.quality_score < 85:
            raise ValueError("AI_CANDIDATE_QUALITY_TOO_LOW")

        point = self.session.get(KnowledgePoint, candidate.knowledge_point_id)
        if point is None or point.status != "active":
            raise ValueError("AI_CANDIDATE_KNOWLEDGE_POINT_INVALID")
        self._revalidate(candidate, point)
        content_hash = calculate_candidate_content_hash(candidate)
        duplicate = self.questions.get_by_content_hash(content_hash)
        if duplicate is not None:
            raise ValueError("AI_CANDIDATE_DUPLICATE_QUESTION")

        try:
            question = self.questions.create(
                CandidateToQuestionMapper.map(candidate, point, content_hash)
            )
            candidate.content_hash = content_hash
            self.candidates.mark_published(candidate, question.id, datetime.now(timezone.utc))
            self.session.commit()
            return question
        except Exception:
            self.session.rollback()
            raise

    def _revalidate(self, candidate: AICandidateQuestion, point: KnowledgePoint) -> None:
        candidate_schema = CandidateQuestion.model_validate({
            "questionType": candidate.question_type,
            "difficulty": candidate.difficulty,
            "stem": candidate.stem,
            "options": candidate.options,
            "standardAnswer": candidate.standard_answer,
            "explanation": candidate.explanation,
            "scoringCriteria": candidate.scoring_criteria,
            "keySteps": candidate.key_steps,
            "commonMistakes": candidate.common_mistakes,
            "totalScore": candidate.total_score,
        })
        validation = self.validator.validate(candidate_schema, QuestionGenerationContext(
            requested_difficulty=candidate.difficulty,
            allowed_question_types=(candidate.question_type,),
            supported_question_types=tuple(point.supported_question_types),
        ))
        if not validation.valid:
            raise ValueError("AI_CANDIDATE_REVALIDATION_FAILED")
