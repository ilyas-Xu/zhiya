from typing import Dict

from app.core.errors import AppError
from app.repositories.task_repository import TaskRecord, task_repository


class TaskService:
    def create_task(self, *, task_type: str, task_params: Dict, status: str, trace_id: str) -> TaskRecord:
        return task_repository.create(
            task_type=task_type,
            task_params=task_params,
            status=status,
            trace_id=trace_id,
        )

    def get_task(self, task_id: int) -> TaskRecord:
        record = task_repository.get(task_id)
        if record is None:
            raise AppError(
                code="TASK_NOT_FOUND",
                message="task not found",
                status_code=404,
                details=[{"field": "task_id", "reason": "no task exists for the given identifier"}],
            )
        return record


task_service = TaskService()
