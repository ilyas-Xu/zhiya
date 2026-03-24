from fastapi import APIRouter

from app.api.routes.health import router as health_router
from app.api.routes.matches import router as matches_router
from app.api.routes.resumes import router as resumes_router
from app.api.routes.student_profiles import router as student_profiles_router
from app.api.routes.tasks import router as tasks_router
from app.api.routes.uploads import router as uploads_router

api_router = APIRouter()
api_router.include_router(health_router, prefix="/health", tags=["health"])
api_router.include_router(uploads_router, tags=["uploads"])
api_router.include_router(resumes_router, tags=["resumes"])
api_router.include_router(student_profiles_router, tags=["student_profiles"])
api_router.include_router(matches_router, tags=["matches"])
api_router.include_router(tasks_router, tags=["tasks"])
