from typing import Dict

from app.core.request_context import trace_id_var
from app.services.task_service import task_service


def create_placeholder_task(task_type: str, task_params: Dict, status: str = "pending") -> int:
    task = task_service.create_task(
        task_type=task_type,
        task_params=task_params,
        status=status,
        trace_id=trace_id_var.get() or "system",
    )
    return task.task_id
