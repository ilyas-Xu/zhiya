from typing import Any, Dict, Optional

from pydantic import BaseModel


class TaskData(BaseModel):
    task_id: int
    task_type: str
    status: str
    trace_id: Optional[str]
    task_params: Dict[str, Any]
    retry_count: int
    error_msg: Optional[str]
    started_at: Optional[str]
    finished_at: Optional[str]
