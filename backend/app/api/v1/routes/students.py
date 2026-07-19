from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.common import ApiResponse
from app.schemas.entities import CurrentStudentUpdate, StudentRead
from app.services import StudentService

router = APIRouter(prefix="/students", tags=["students"])


@router.get("/current", response_model=ApiResponse[StudentRead])
def get_current_student(session: Session = Depends(get_db)) -> ApiResponse[StudentRead]:
    student = StudentService(session).get_current()
    return ApiResponse(data=StudentRead.model_validate(student))


@router.patch("/current", response_model=ApiResponse[StudentRead])
def update_current_student(payload: CurrentStudentUpdate, session: Session = Depends(get_db)) -> ApiResponse[StudentRead]:
    student = StudentService(session).update_current(payload.model_dump(exclude_unset=True))
    return ApiResponse(data=StudentRead.model_validate(student), message="学生信息已更新")
