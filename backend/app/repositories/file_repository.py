from dataclasses import dataclass
from datetime import datetime, timezone
from itertools import count
from threading import Lock
from typing import Dict, Optional


@dataclass
class StoredFileRecord:
    file_id: int
    file_name: str
    content_type: str
    size: int
    category: str
    storage_path: str
    owner_role: str
    owner_id: int
    created_at: str


class InMemoryFileRepository:
    def __init__(self) -> None:
        self._id_counter = count(500)
        self._items: Dict[int, StoredFileRecord] = {}
        self._lock = Lock()

    def create(
        self,
        *,
        file_name: str,
        content_type: str,
        size: int,
        category: str,
        storage_path: str,
        owner_role: str,
        owner_id: int,
    ) -> StoredFileRecord:
        with self._lock:
            file_id = next(self._id_counter)
            record = StoredFileRecord(
                file_id=file_id,
                file_name=file_name,
                content_type=content_type,
                size=size,
                category=category,
                storage_path=storage_path,
                owner_role=owner_role,
                owner_id=owner_id,
                created_at=datetime.now(timezone.utc).isoformat(),
            )
            self._items[file_id] = record
            return record

    def get(self, file_id: int) -> Optional[StoredFileRecord]:
        return self._items.get(file_id)


file_repository = InMemoryFileRepository()
