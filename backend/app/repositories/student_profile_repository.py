from dataclasses import dataclass, field
from datetime import datetime, timezone
from itertools import count
from threading import Lock
from typing import Any, Dict, List, Optional


@dataclass
class StudentScoreHistoryRecord:
    history_id: int
    student_id: int
    profile_version: str
    completeness_score: int
    competitiveness_score: int
    competitiveness_breakdown: Dict[str, int]
    created_at: str


@dataclass
class StudentProfileRecord:
    student_id: int
    profile_data: Dict[str, Any]
    version_number: int
    profile_version: str
    updated_at: str
    generated_at: Optional[str] = None
    completeness_score: Optional[int] = None
    competitiveness_score: Optional[int] = None
    competitiveness_breakdown: Dict[str, int] = field(default_factory=dict)
    tags: List[str] = field(default_factory=list)
    embedding_version: Optional[str] = None


class InMemoryStudentProfileRepository:
    def __init__(self) -> None:
        self._profiles: Dict[int, StudentProfileRecord] = {}
        self._histories: Dict[int, List[StudentScoreHistoryRecord]] = {}
        self._history_id_counter = count(1)
        self._lock = Lock()

    def upsert(self, *, student_id: int, profile_data: Dict[str, Any]) -> StudentProfileRecord:
        with self._lock:
            existing = self._profiles.get(student_id)
            version_number = existing.version_number + 1 if existing else 1
            now = datetime.now(timezone.utc).isoformat()
            record = StudentProfileRecord(
                student_id=student_id,
                profile_data=profile_data,
                version_number=version_number,
                profile_version=f"v{version_number}",
                updated_at=now,
            )
            self._profiles[student_id] = record
            return record

    def get(self, student_id: int) -> Optional[StudentProfileRecord]:
        return self._profiles.get(student_id)

    def set_generated(
        self,
        *,
        student_id: int,
        completeness_score: int,
        competitiveness_score: int,
        competitiveness_breakdown: Dict[str, int],
        tags: List[str],
        embedding_version: str,
    ) -> StudentProfileRecord:
        with self._lock:
            record = self._profiles[student_id]
            now = datetime.now(timezone.utc).isoformat()
            record.completeness_score = completeness_score
            record.competitiveness_score = competitiveness_score
            record.competitiveness_breakdown = competitiveness_breakdown
            record.tags = tags
            record.embedding_version = embedding_version
            record.generated_at = now
            record.updated_at = now
            return record

    def append_history(
        self,
        *,
        student_id: int,
        profile_version: str,
        completeness_score: int,
        competitiveness_score: int,
        competitiveness_breakdown: Dict[str, int],
    ) -> StudentScoreHistoryRecord:
        with self._lock:
            history = StudentScoreHistoryRecord(
                history_id=next(self._history_id_counter),
                student_id=student_id,
                profile_version=profile_version,
                completeness_score=completeness_score,
                competitiveness_score=competitiveness_score,
                competitiveness_breakdown=competitiveness_breakdown,
                created_at=datetime.now(timezone.utc).isoformat(),
            )
            self._histories.setdefault(student_id, []).append(history)
            return history

    def list_histories(self, *, student_id: int, page: int, page_size: int) -> Dict[str, Any]:
        items = list(reversed(self._histories.get(student_id, [])))
        total = len(items)
        start = (page - 1) * page_size
        end = start + page_size
        page_items = items[start:end]
        return {
            "items": [
                {
                    "history_id": item.history_id,
                    "profile_version": item.profile_version,
                    "completeness_score": item.completeness_score,
                    "competitiveness_score": item.competitiveness_score,
                    "competitiveness_breakdown": item.competitiveness_breakdown,
                    "created_at": item.created_at,
                }
                for item in page_items
            ],
            "total": total,
            "page": page,
            "page_size": page_size,
        }


student_profile_repository = InMemoryStudentProfileRepository()
