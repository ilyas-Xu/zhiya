from fastapi import APIRouter

from app.core.response import success_response
from app.schemas.task import TaskData
from app.services.task_service import task_service

router = APIRouter()


def _build_task_response(task_id: int):
    record = task_service.get_task(task_id)
    payload = TaskData(
        task_id=record.task_id,
        task_type=record.task_type,
        status=record.status,
        trace_id=record.trace_id,
        task_params=record.task_params,
        retry_count=record.retry_count,
        error_msg=record.error_msg,
        started_at=record.started_at,
        finished_at=record.finished_at,
    )
    return success_response(payload.model_dump())


@router.get("/tasks/{task_id}", summary="Unified task status query")
def get_task(task_id: int):
    return _build_task_response(task_id)


@router.get("/admin/tasks/{task_id}", summary="Admin alias for task status query")
def get_admin_task(task_id: int):
    return _build_task_response(task_id)
