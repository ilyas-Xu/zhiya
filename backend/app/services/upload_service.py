from datetime import datetime
from pathlib import Path
from typing import Dict, Iterable, Tuple

from fastapi import UploadFile

from app.core.config import settings
from app.core.errors import AppError
from app.repositories.file_repository import StoredFileRecord, file_repository


ALLOWED_EXTENSIONS: Dict[str, Iterable[str]] = {
    "resume": ("pdf", "doc", "docx"),
    "job_import": ("xls", "xlsx", "csv"),
    "general": ("pdf", "doc", "docx", "xls", "xlsx", "csv", "txt", "json"),
}


class UploadService:
    def store_file(
        self,
        *,
        upload_file: UploadFile,
        category: str,
        owner_role: str,
        owner_id: int,
    ) -> Tuple[StoredFileRecord, str]:
        extension = self._extract_extension(upload_file.filename or "")
        allowed_extensions = set(ALLOWED_EXTENSIONS.get(category, ALLOWED_EXTENSIONS["general"]))
        if extension not in allowed_extensions:
            raise AppError(
                code="FILE_TYPE_NOT_SUPPORTED",
                message="file type is not supported",
                status_code=400,
                details=[{"field": "file", "reason": f"allowed types: {', '.join(sorted(allowed_extensions))}"}],
            )

        content = upload_file.file.read()
        size = len(content)
        max_size = settings.max_upload_size_mb * 1024 * 1024

        if size == 0:
            raise AppError(
                code="VALIDATION_ERROR",
                message="uploaded file cannot be empty",
                status_code=422,
                details=[{"field": "file", "reason": "file content is empty"}],
            )

        if size > max_size:
            raise AppError(
                code="FILE_TOO_LARGE",
                message="uploaded file exceeds size limit",
                status_code=400,
                details=[{"field": "file", "reason": f"max size is {settings.max_upload_size_mb}MB"}],
            )

        record = file_repository.create(
            file_name=upload_file.filename or "unknown",
            content_type=upload_file.content_type or "application/octet-stream",
            size=size,
            category=category,
            storage_path="",
            owner_role=owner_role,
            owner_id=owner_id,
        )

        date_segment = datetime.utcnow().strftime("%Y%m%d")
        safe_name = (upload_file.filename or "upload.bin").replace(" ", "_")
        relative_path = Path(category) / date_segment / f"{record.file_id:06d}_{safe_name}"
        absolute_path = settings.upload_dir / relative_path
        absolute_path.parent.mkdir(parents=True, exist_ok=True)
        absolute_path.write_bytes(content)

        record.storage_path = relative_path.as_posix()
        return record, extension

    def _extract_extension(self, file_name: str) -> str:
        return file_name.rsplit(".", 1)[-1].lower() if "." in file_name else ""


upload_service = UploadService()
