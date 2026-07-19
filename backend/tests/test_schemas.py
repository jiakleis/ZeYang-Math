from app.schemas.entities import StudentCreate


def test_schema_accepts_and_outputs_camel_case() -> None:
    student = StudentCreate.model_validate({
        "nickname": "泽洋",
        "grade": "初二",
        "learningTarget": "提高数学成绩",
        "dailyQuestionGoal": 12,
    })
    assert student.learning_target == "提高数学成绩"
    assert student.model_dump(by_alias=True)["dailyQuestionGoal"] == 12
