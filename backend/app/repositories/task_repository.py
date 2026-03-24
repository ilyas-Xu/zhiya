from dataclasses import dataclass
from datetime import datetime, timezone
from itertools import count
from threading import Lock
from typing import Dict, Optional


@dataclass
class TaskRecord:
    task_id: int
    task_type: str
    status: str
    trace_id: str
    task_params: dict
    retry_count: int = 0
    error_msg: Optional[str] = None
    started_at: Optional[str] = None
    finished_at: Optional[str] = None


class InMemoryTaskRepository:
    def __init__(self) -> None:
        self._id_counter = count(1000)
        self._items: Dict[int, TaskRecord] = {}
        self._lock = Lock()

    def create(self, *, task_type: str, task_params: dict, status: str, trace_id: str) -> TaskRecord:
        with self._lock:
            task_id = next(self._id_counter)
            now = datetime.now(timezone.utc).isoformat()
            record = TaskRecord(
                task_id=task_id,
                task_type=task_type,
                status=status,
                trace_id=trace_id,
                task_params=task_params,
                started_at=now if status in {"running", "success", "failed"} else None,
                finished_at=now if status in {"success", "failed"} else None,
            )
            self._items[task_id] = record
            return record

    def get(self, task_id: int) -> Optional[TaskRecord]:
        return self._items.get(task_id)


task_repository = InMemoryTaskRepository()
