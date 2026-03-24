from fastapi import APIRouter

from app.core.config import settings
from app.core.response import success_response
from app.schemas.health import HealthData

router = APIRouter()


@router.get("", summary="Health check")
def healthcheck():
    payload = HealthData(
        status="ok",
        app_name=settings.app_name,
        app_version=settings.app_version,
        environment=settings.app_env,
    )
    return success_response(payload.model_dump())
