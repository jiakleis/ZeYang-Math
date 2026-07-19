from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Path, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.common import ApiResponse
from app.schemas.entities import KnowledgePointListData, KnowledgePointRead
from app.services import KnowledgePointService

router = APIRouter(prefix="/knowledge-points", tags=["knowledge-points"])
GradeFilter = Literal["初一", "初二", "初三", "中考综合"]


@router.get("", response_model=ApiResponse[KnowledgePointListData])
def list_knowledge_points(
    grade: GradeFilter | None = Query(default=None),
    exam_category: str | None = Query(default=None, alias="examCategory", min_length=1),
    session: Session = Depends(get_db),
) -> ApiResponse[KnowledgePointListData]:
    points = KnowledgePointService(session).list_points(grade=grade, exam_category=exam_category)
    items = [KnowledgePointRead.model_validate(point) for point in points]
    return ApiResponse(data=KnowledgePointListData(items=items, total=len(items)))


@router.get("/{point_id}", response_model=ApiResponse[KnowledgePointRead])
def get_knowledge_point(point_id: Annotated[str, Path(min_length=1)], session: Session = Depends(get_db)) -> ApiResponse[KnowledgePointRead]:
    point = KnowledgePointService(session).get_point(point_id)
    if point is None:
        raise HTTPException(status_code=404, detail="知识点不存在")
    return ApiResponse(data=KnowledgePointRead.model_validate(point))
