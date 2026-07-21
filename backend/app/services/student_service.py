from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import Student
from app.repositories import StudentRepository

CURRENT_STUDENT_ID = "student-current"


class StudentService:
    def __init__(self, session: Session) -> None:
        self.session = session
        self.repository = StudentRepository(session)

    def get_current(self) -> Student:
        student = self.repository.get(CURRENT_STUDENT_ID)
        if student is None:
            try:
                student = self.repository.create({
                    "id": CURRENT_STUDENT_ID,
                    "nickname": "泽洋同学",
                    "grade": "初二",
                    "learning_target": "巩固初中数学基础",
                    "daily_question_goal": 10,
                    "streak_days": 0,
                })
                self.repository.commit()
            except IntegrityError:
                self.session.rollback()
                student = self.repository.get(CURRENT_STUDENT_ID)
                if student is None:
                    raise
        return student

    def update_current(self, values: dict) -> Student:
        student = self.get_current()
        self.repository.update(student, values)
        self.repository.commit()
        return student
