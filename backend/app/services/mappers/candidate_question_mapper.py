from app.models import AICandidateQuestion, KnowledgePoint


class CandidateToQuestionMapper:
    @staticmethod
    def map(
        candidate: AICandidateQuestion,
        knowledge_point: KnowledgePoint,
        content_hash: str,
    ) -> dict[str, object]:
        scoring = None
        if candidate.scoring_criteria:
            scoring = [
                {
                    "id": item.get("criterion_id", item.get("id")),
                    "description": item["description"],
                    "score": item["score"],
                    "required": item.get("required", False),
                }
                for item in candidate.scoring_criteria
            ]
        return {
            "generation_batch_id": candidate.generation_batch_id,
            "grade_scope": knowledge_point.grades[0] if knowledge_point.grades else "中考综合",
            "exam_category": knowledge_point.exam_category,
            "category": knowledge_point.category,
            "topic": knowledge_point.name,
            "knowledge_point_id": knowledge_point.id,
            "knowledge_point_name": knowledge_point.name,
            "question_type": candidate.question_type,
            "difficulty": candidate.difficulty,
            "stem": candidate.stem,
            "options": candidate.options,
            "standard_answer": candidate.standard_answer,
            "explanation": candidate.explanation,
            "scoring_criteria": scoring,
            "key_steps": candidate.key_steps,
            "common_mistakes": candidate.common_mistakes,
            "total_score": candidate.total_score,
            "source_type": "ai",
            "content_hash": content_hash,
            "validation_status": "valid",
            "prompt_version": candidate.prompt_version,
        }
