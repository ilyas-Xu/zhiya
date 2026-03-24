from dataclasses import dataclass
from datetime import datetime, timezone
from threading import Lock
from typing import Any, Dict, List, Optional


@dataclass
class ResumeParseResultRecord:
    task_id: int
    resume_file_id: int
    student_id: int
    parse_status: str
    parsed_profile: Dict[str, Any]
    field_suggestions: List[Dict[str, str]]
    created_at: str


class InMemoryResumeParseRepository:
    def __init__(self) -> None:
        self._items: Dict[int, ResumeParseResultRecord] = {}
        self._lock = Lock()

    def save(
        self,
        *,
        task_id: int,
        resume_file_id: int,
        student_id: int,
        parse_status: str,
        parsed_profile: Dict[str, Any],
        field_suggestions: List[Dict[str, str]],
    ) -> ResumeParseResultRecord:
        with self._lock:
            record = ResumeParseResultRecord(
                task_id=task_id,
                resume_file_id=resume_file_id,
                student_id=student_id,
                parse_status=parse_status,
                parsed_profile=parsed_profile,
                field_suggestions=field_suggestions,
                created_at=datetime.now(timezone.utc).isoformat(),
            )
            self._items[task_id] = record
            return record

    def get(self, task_id: int) -> Optional[ResumeParseResultRecord]:
        return self._items.get(task_id)


resume_parse_repository = InMemoryResumeParseRepository()
