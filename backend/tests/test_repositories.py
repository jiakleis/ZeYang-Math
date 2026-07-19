from app.repositories import StudentRepository


def test_student_repository_crud(db_session) -> None:
    repository = StudentRepository(db_session)
    student = repository.create({
        "nickname": "泽洋",
        "grade": "初二",
        "learning_target": "巩固基础",
        "daily_question_goal": 10,
    })
    repository.commit()
    assert student.id
    assert repository.get(student.id).nickname == "泽洋"
    assert len(repository.list()) == 1

    repository.update(student, {"nickname": "泽洋同学", "streak_days": 1})
    repository.commit()
    assert repository.get(student.id).nickname == "泽洋同学"
    assert repository.get(student.id).streak_days == 1

    repository.delete(student)
    repository.commit()
    assert repository.get(student.id) is None
