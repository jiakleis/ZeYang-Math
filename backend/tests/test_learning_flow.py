from sqlalchemy import select

from app.database.seed import import_knowledge_seed, import_question_seed
from app.models import AIGenerationBatch, AnswerRecord, ErrorBook, MasteryRecord, Question
from app.services import mastery_status, normalize_answer


def seed_local_bank(db_session) -> None:
    import_knowledge_seed(db_session)
    import_question_seed(db_session)


def create_objective_practice(api_client) -> dict:
    response = api_client.post("/api/v1/practices", json={
        "grade": "初一",
        "knowledgePointId": "EQU_LINEAR_BASIC",
        "difficulty": "medium",
        "questionCount": 2,
    })
    assert response.status_code == 201
    return response.json()["data"]


def test_create_practice_from_local_question_bank(api_client, db_session) -> None:
    seed_local_bank(db_session)
    detail = create_objective_practice(api_client)
    assert detail["practice"]["status"] == "created"
    assert detail["practice"]["requestedQuestionCount"] == 2
    assert len(detail["questions"]) == 2
    assert {item["question"]["questionType"] for item in detail["questions"]} == {"choice", "fill"}


def test_practice_count_is_adjusted_to_available_questions(api_client, db_session) -> None:
    seed_local_bank(db_session)
    response = api_client.post("/api/v1/practices", json={
        "grade": "初二",
        "knowledgePointId": "FUNC_LINEAR_GRAPH",
        "difficulty": "medium",
        "questionCount": 10,
        "questionTypes": ["choice", "fill"],
    })
    assert response.status_code == 201
    data = response.json()["data"]
    assert data["practice"]["requestedQuestionCount"] == 1
    assert len(data["questions"]) == 1
    assert data["adjustmentMessage"] == "当前练习题较少，已调整为可完成数量"


def test_practice_availability_reports_adjustment_and_empty_state(api_client, db_session) -> None:
    seed_local_bank(db_session)
    adjusted = api_client.get("/api/v1/practices/availability", params={
        "knowledgePointId": "FUNC_LINEAR_GRAPH",
        "difficulty": "medium",
        "questionTypes": ["choice", "fill"],
        "requestedCount": 10,
    })
    assert adjusted.status_code == 200
    assert adjusted.json()["data"] == {
        "availableCount": 1,
        "canStart": True,
        "suggestedCount": 1,
        "message": "当前练习题较少，可完成 1 题",
    }

    empty = api_client.get("/api/v1/practices/availability", params={
        "knowledgePointId": "FUNC_LINEAR_GRAPH",
        "difficulty": "hard",
        "questionTypes": ["solution"],
        "requestedCount": 5,
    })
    assert empty.status_code == 200
    assert empty.json()["data"]["canStart"] is False
    assert "更换专题、题型或难度" in empty.json()["data"]["message"]


def test_practice_recommendation_can_start_immediately(api_client, db_session) -> None:
    seed_local_bank(db_session)
    response = api_client.get("/api/v1/practices/recommendation", params={"grade": "初二"})
    assert response.status_code == 200
    recommendation = response.json()["data"]
    assert recommendation["questionCount"] > 0
    assert recommendation["questionCount"] <= recommendation["availableCount"]
    created = api_client.post("/api/v1/practices", json={
        "grade": "初二",
        "knowledgePointId": recommendation["knowledgePointId"],
        "difficulty": recommendation["difficulty"],
        "questionCount": recommendation["questionCount"],
        "questionTypes": recommendation["questionTypes"],
    })
    assert created.status_code == 201


def test_practice_creation_without_available_questions_is_student_friendly(api_client, db_session) -> None:
    seed_local_bank(db_session)
    response = api_client.post("/api/v1/practices", json={
        "grade": "初二",
        "knowledgePointId": "FUNC_LINEAR_GRAPH",
        "difficulty": "hard",
        "questionCount": 5,
        "questionTypes": ["solution"],
    })
    assert response.status_code == 400
    message = response.json()["error"]["message"]
    assert message == "当前没有符合条件的练习题，请更换专题、题型或难度后再试"
    assert all(term not in message for term in ("数据库", "Question", "Repository", "API"))


def test_save_answer_and_rule_grading(api_client, db_session) -> None:
    seed_local_bank(db_session)
    detail = create_objective_practice(api_client)
    practice_id = detail["practice"]["id"]
    by_type = {item["question"]["questionType"]: item["question"] for item in detail["questions"]}

    choice = api_client.put(
        f"/api/v1/practices/{practice_id}/answers/{by_type['choice']['id']}",
        json={"studentAnswer": "B", "timeUsedSeconds": 12},
    )
    fill = api_client.put(
        f"/api/v1/practices/{practice_id}/answers/{by_type['fill']['id']}",
        json={"studentAnswer": "999", "timeUsedSeconds": 8},
    )
    assert choice.status_code == 200
    assert choice.json()["data"]["answerStatus"] == "answered"
    assert fill.status_code == 200

    submitted = api_client.post(f"/api/v1/practices/{practice_id}/submit")
    assert submitted.status_code == 200
    assert submitted.json()["data"]["gradedCount"] == 2
    assert submitted.json()["data"]["pendingCount"] == 0

    answers = list(db_session.scalars(select(AnswerRecord).where(AnswerRecord.practice_id == practice_id)))
    assert sorted(answer.is_correct for answer in answers) == [False, True]
    assert all(answer.grading_method == "rule" for answer in answers)


def test_result_error_book_and_mastery_are_created(api_client, db_session) -> None:
    seed_local_bank(db_session)
    detail = create_objective_practice(api_client)
    practice_id = detail["practice"]["id"]
    questions = detail["questions"]
    correct = next(item["question"] for item in questions if item["question"]["questionType"] == "choice")
    wrong = next(item["question"] for item in questions if item["question"]["questionType"] == "fill")
    api_client.put(f"/api/v1/practices/{practice_id}/answers/{correct['id']}", json={"studentAnswer": "B"})
    api_client.put(f"/api/v1/practices/{practice_id}/answers/{wrong['id']}", json={"studentAnswer": "0"})
    api_client.post(f"/api/v1/practices/{practice_id}/submit")

    result = api_client.get(f"/api/v1/practices/{practice_id}/result")
    assert result.status_code == 200
    data = result.json()["data"]
    assert data["score"] == 4
    assert data["totalScore"] == 8
    assert data["accuracy"] == 50
    assert data["correctCount"] == 1
    assert len(data["errors"]) == 1
    assert data["errors"][0]["questionId"] == wrong["id"]

    error = db_session.scalar(select(ErrorBook))
    assert error is not None
    assert error.question_id == wrong["id"]
    assert error.status == "pending"

    mastery = db_session.scalar(select(MasteryRecord))
    assert mastery is not None
    assert mastery.score == 50
    assert mastery.status == "weak"
    assert mastery.correct_count == 1
    assert mastery.wrong_count == 1


def test_subjective_answer_is_saved_but_not_auto_graded(api_client, db_session) -> None:
    seed_local_bank(db_session)
    response = api_client.post("/api/v1/practices", json={
        "grade": "初一",
        "knowledgePointId": "EQU_LINEAR_BASIC",
        "difficulty": "medium",
        "questionCount": 1,
        "questionTypes": ["calculation"],
    })
    detail = response.json()["data"]
    practice_id = detail["practice"]["id"]
    question_id = detail["questions"][0]["question"]["id"]
    api_client.put(f"/api/v1/practices/{practice_id}/answers/{question_id}", json={"studentAnswer": "x=6"})
    submitted = api_client.post(f"/api/v1/practices/{practice_id}/submit")
    assert submitted.json()["data"]["gradedCount"] == 0
    assert submitted.json()["data"]["pendingCount"] == 1
    assert db_session.scalar(select(ErrorBook)) is None
    assert db_session.scalar(select(MasteryRecord)) is None


def test_unanswered_question_is_not_wrong_or_included_in_mastery(api_client, db_session) -> None:
    seed_local_bank(db_session)
    response = api_client.post("/api/v1/practices", json={
        "grade": "初一",
        "knowledgePointId": "EQU_LINEAR_BASIC",
        "difficulty": "medium",
        "questionCount": 3,
        "questionTypes": ["choice", "fill", "calculation"],
    })
    assert response.status_code == 201
    detail = response.json()["data"]
    practice_id = detail["practice"]["id"]
    by_type = {item["question"]["questionType"]: item["question"] for item in detail["questions"]}

    api_client.put(
        f"/api/v1/practices/{practice_id}/answers/{by_type['choice']['id']}",
        json={"studentAnswer": "wrong"},
    )
    api_client.put(
        f"/api/v1/practices/{practice_id}/answers/{by_type['fill']['id']}",
        json={"studentAnswer": by_type["fill"]["standardAnswer"]},
    )
    submitted = api_client.post(f"/api/v1/practices/{practice_id}/submit")
    assert submitted.status_code == 200
    assert submitted.json()["data"]["gradedCount"] == 2
    assert submitted.json()["data"]["pendingCount"] == 0

    answers = {
        answer.question_id: answer
        for answer in db_session.scalars(select(AnswerRecord).where(AnswerRecord.practice_id == practice_id))
    }
    assert answers[by_type["choice"]["id"]].answer_status == "graded"
    assert answers[by_type["choice"]["id"]].is_correct is False
    assert answers[by_type["fill"]["id"]].answer_status == "graded"
    assert answers[by_type["fill"]["id"]].is_correct is True
    unanswered = answers[by_type["calculation"]["id"]]
    assert unanswered.answer_status == "unanswered"
    assert unanswered.is_correct is None
    assert unanswered.score is None

    errors = list(db_session.scalars(select(ErrorBook)))
    assert [error.question_id for error in errors] == [by_type["choice"]["id"]]
    mastery = db_session.scalar(select(MasteryRecord))
    assert mastery is not None
    assert mastery.answer_count == 2
    assert mastery.correct_count == 1
    assert mastery.wrong_count == 1

    result = api_client.get(f"/api/v1/practices/{practice_id}/result").json()["data"]
    assert result["unansweredQuestionIds"] == [by_type["calculation"]["id"]]


def test_simple_grading_and_mastery_boundaries() -> None:
    assert normalize_answer(" 5 x ") == "5x"
    assert [mastery_status(value) for value in [59, 60, 79, 80, 89, 90, 100]] == [
        "weak", "average", "average", "mastered", "mastered", "proficient", "proficient"
    ]


def create_inequality_choice_practice(api_client) -> dict:
    response = api_client.post("/api/v1/practices", json={
        "grade": "初二",
        "knowledgePointId": "INEQ_LINEAR",
        "difficulty": "medium",
        "questionCount": 1,
        "questionTypes": ["choice"],
    })
    assert response.status_code == 201
    return response.json()["data"]


def test_choice_key_a_is_saved_and_graded_correctly(api_client, db_session) -> None:
    seed_local_bank(db_session)
    detail = create_inequality_choice_practice(api_client)
    practice_id = detail["practice"]["id"]
    question_id = detail["questions"][0]["question"]["id"]
    api_client.put(f"/api/v1/practices/{practice_id}/answers/{question_id}", json={"studentAnswer": "A"})
    api_client.post(f"/api/v1/practices/{practice_id}/submit")
    answer = db_session.scalar(select(AnswerRecord).where(AnswerRecord.practice_id == practice_id))
    assert answer is not None
    assert answer.student_answer == "A"
    assert answer.is_correct is True


def test_choice_key_b_is_saved_and_graded_wrong(api_client, db_session) -> None:
    seed_local_bank(db_session)
    detail = create_inequality_choice_practice(api_client)
    practice_id = detail["practice"]["id"]
    question_id = detail["questions"][0]["question"]["id"]
    api_client.put(f"/api/v1/practices/{practice_id}/answers/{question_id}", json={"studentAnswer": "B"})
    api_client.post(f"/api/v1/practices/{practice_id}/submit")
    answer = db_session.scalar(select(AnswerRecord).where(AnswerRecord.practice_id == practice_id))
    assert answer is not None
    assert answer.student_answer == "B"
    assert answer.is_correct is False


def test_fake_provider_question_is_excluded_from_regular_practice(api_client, db_session) -> None:
    seed_local_bank(db_session)
    batch = AIGenerationBatch(
        operation="generateQuestions", provider="fake", model="fake-question-model",
        prompt_version="question-generation.v1", status="succeeded",
        requested_count=1, generated_count=1, valid_count=1, invalid_count=0,
    )
    db_session.add(batch)
    db_session.flush()
    fake_question = Question(
        id="fake-practice-question", generation_batch_id=batch.id, grade_scope="初二",
        exam_category="方程与不等式", category="一元一次方程", topic="测试题",
        knowledge_point_id="EQU_LINEAR_BASIC", knowledge_point_name="一元一次方程",
        question_type="choice", difficulty="medium", stem="FakeProvider测试题",
        options=[{"key":"A","content":"1"},{"key":"B","content":"2"},{"key":"C","content":"3"},{"key":"D","content":"4"}],
        standard_answer="A", explanation="测试", scoring_criteria=None, key_steps=[], common_mistakes=[],
        total_score=4, source_type="ai", content_hash="f" * 64,
        validation_status="valid", prompt_version="question-generation.v1",
    )
    db_session.add(fake_question)
    db_session.commit()
    response = api_client.post("/api/v1/practices", json={
        "grade":"初二", "knowledgePointId":"EQU_LINEAR_BASIC", "difficulty":"medium",
        "questionCount":20, "questionTypes":["choice"],
    })
    assert response.status_code == 201
    ids = {item["question"]["id"] for item in response.json()["data"]["questions"]}
    assert fake_question.id not in ids
