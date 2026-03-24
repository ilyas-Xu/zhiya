from dataclasses import dataclass
from datetime import datetime, timezone
from itertools import count
from threading import Lock
from typing import Any, Dict, List, Optional


@dataclass
class MatchResultRecord:
    id: int
    student_id: int
    intent_category_id: int
    overall_score: int
    dimension_scores: Dict[str, int]
    gap_analysis: Dict[str, Any]
    advice: Dict[str, List[str]]
    top_jobs: List[Dict[str, Any]]
    created_at: str


class InMemoryMatchResultRepository:
    def __init__(self) -> None:
        self._id_counter = count(5000)
        self._items: Dict[int, MatchResultRecord] = {}
        self._lock = Lock()

    def create(
        self,
        *,
        student_id: int,
        intent_category_id: int,
        overall_score: int,
        dimension_scores: Dict[str, int],
        gap_analysis: Dict[str, Any],
        advice: Dict[str, List[str]],
        top_jobs: List[Dict[str, Any]],
    ) -> MatchResultRecord:
        with self._lock:
            match_id = next(self._id_counter)
            record = MatchResultRecord(
                id=match_id,
                student_id=student_id,
                intent_category_id=intent_category_id,
                overall_score=overall_score,
                dimension_scores=dimension_scores,
                gap_analysis=gap_analysis,
                advice=advice,
                top_jobs=top_jobs,
                created_at=datetime.now(timezone.utc).isoformat(),
            )
            self._items[match_id] = record
            return record

    def get(self, match_id: int) -> Optional[MatchResultRecord]:
        return self._items.get(match_id)


match_result_repository = InMemoryMatchResultRepository()
