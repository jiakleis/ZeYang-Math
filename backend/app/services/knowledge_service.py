from sqlalchemy.orm import Session

from app.models import KnowledgePoint
from app.repositories import KnowledgePointRepository


class KnowledgePointService:
    def __init__(self, session: Session) -> None:
        self.repository = KnowledgePointRepository(session)

    def list_points(self, *, grade: str | None = None, exam_category: str | None = None) -> list[KnowledgePoint]:
        return self.repository.query(grade=grade, exam_category=exam_category)

    def get_point(self, point_id: str) -> KnowledgePoint | None:
        return self.repository.get(point_id)
