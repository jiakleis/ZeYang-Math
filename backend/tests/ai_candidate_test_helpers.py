from app.models import AICandidateQuestion, AIGenerationBatch, KnowledgePoint


def seed_candidate_context(db_session, *, suffix: str = "1") -> tuple[KnowledgePoint, AIGenerationBatch]:
    point = KnowledgePoint(
        id=f"kp-test-{suffix}",
        code=f"KP-TEST-{suffix}",
        name="一元一次方程",
        grades=["初一"],
        exam_category="代数",
        category="方程",
        supported_question_types=["choice", "fill", "calculation", "solution"],
        status="active",
    )
    batch = AIGenerationBatch(
        operation="generateQuestions",
        provider="fake",
        model="fake-question-model",
        prompt_version="question-generation.v1",
        status="succeeded",
        requested_count=1,
        generated_count=1,
        valid_count=1,
        invalid_count=0,
    )
    db_session.add_all([point, batch])
    db_session.commit()
    return point, batch


def make_candidate(
    db_session,
    *,
    suffix: str = "1",
    status: str = "review_pending",
    validation_status: str = "valid",
    quality_score: int = 100,
    stem: str | None = None,
    context: tuple[KnowledgePoint, AIGenerationBatch] | None = None,
) -> AICandidateQuestion:
    point, batch = context or seed_candidate_context(db_session, suffix=suffix)
    candidate = AICandidateQuestion(
        id=f"candidate-{suffix}",
        generation_batch_id=batch.id,
        knowledge_point_id=point.id,
        question_type="choice",
        difficulty="medium",
        stem=stem or f"方程 x + {suffix} = 3 的解是？",
        options=[
            {"key": "A", "content": "x=0"},
            {"key": "B", "content": "x=1"},
            {"key": "C", "content": "x=2"},
            {"key": "D", "content": "x=3"},
        ],
        standard_answer="C",
        explanation="移项并计算得到答案。",
        scoring_criteria=None,
        key_steps=[],
        common_mistakes=[],
        total_score=4,
        validation_status=validation_status,
        quality_score=quality_score,
        validation_issues=[],
        candidate_status=status,
        prompt_version="question-generation.v1",
    )
    db_session.add(candidate)
    db_session.commit()
    return candidate
