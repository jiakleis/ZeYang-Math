from fastapi import APIRouter

from app.api.v1.routes.health import router as health_router
from app.api.v1.routes.knowledge_points import router as knowledge_points_router
from app.api.v1.routes.practices import router as practices_router
from app.api.v1.routes.students import router as students_router
from app.api.v1.routes.learning_data import router as learning_data_router
from app.api.v1.routes.ai import router as ai_router
from app.api.v1.routes.ai_generation import router as ai_generation_router
from app.api.v1.routes.ai_candidates import router as ai_candidates_router
from app.api.v1.routes.ai_config import router as ai_config_router

api_router = APIRouter()
api_router.include_router(health_router)
api_router.include_router(knowledge_points_router)
api_router.include_router(students_router)
api_router.include_router(practices_router)
api_router.include_router(learning_data_router)
api_router.include_router(ai_router)
api_router.include_router(ai_generation_router)
api_router.include_router(ai_candidates_router)
api_router.include_router(ai_config_router)
