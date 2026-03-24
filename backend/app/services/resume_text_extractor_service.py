import re
from io import BytesIO
from pathlib import Path
from typing import List, Tuple

from app.core.config import settings
from app.core.errors import AppError
from app.repositories.file_repository import StoredFileRecord

try:
    from docx import Document
except Exception:  # pragma: no cover - optional dependency import guard
    Document = None

try:
    from pypdf import PdfReader
except Exception:  # pragma: no cover - optional dependency import guard
    PdfReader = None


class ResumeTextExtractorService:
    def extract_text(self, *, file_record: StoredFileRecord) -> str:
        file_bytes = self._read_file_bytes(file_record.storage_path)
        extension = self._resolve_extension(file_record.file_name, file_record.storage_path)

        text = ""
        if extension == "pdf":
            text = self._extract_pdf_text(file_bytes)
        elif extension == "docx":
            text = self._extract_docx_text(file_bytes)
        elif extension == "doc":
            text = self._decode_binary(file_bytes)

        if not text.strip():
            text = self._decode_binary(file_bytes)

        normalized = self._normalize_text(text)
        if not normalized:
            raise AppError(
                code="PARSE_TEXT_EMPTY",
                message="resume text extraction failed",
                status_code=422,
                details=[
                    {
                        "field": "resume_file_id",
                        "reason": "no readable text found in uploaded resume",
                    }
                ],
            )

        limit = settings.resume_parse_text_limit_chars
        if limit > 0 and len(normalized) > limit:
            normalized = normalized[:limit]

        return normalized

    def _read_file_bytes(self, storage_path: str) -> bytes:
        if not storage_path:
            raise AppError(
                code="PARSE_FILE_MISSING",
                message="resume storage path is empty",
                status_code=500,
                details=[{"field": "storage_path", "reason": "file metadata is incomplete"}],
            )

        upload_root = settings.upload_dir.resolve()
        target_path = (upload_root / Path(storage_path)).resolve()
        if upload_root != target_path and upload_root not in target_path.parents:
            raise AppError(
                code="PARSE_FILE_INVALID_PATH",
                message="resume storage path is invalid",
                status_code=400,
                details=[{"field": "storage_path", "reason": "path escapes upload directory"}],
            )

        if not target_path.exists() or not target_path.is_file():
            raise AppError(
                code="PARSE_FILE_NOT_FOUND",
                message="resume file not found in storage",
                status_code=404,
                details=[{"field": "storage_path", "reason": "file does not exist on disk"}],
            )

        return target_path.read_bytes()

    def _resolve_extension(self, file_name: str, storage_path: str) -> str:
        file_ext = file_name.rsplit(".", 1)[-1].lower() if "." in file_name else ""
        if file_ext:
            return file_ext
        if "." in storage_path:
            return storage_path.rsplit(".", 1)[-1].lower()
        return ""

    def _extract_pdf_text(self, file_bytes: bytes) -> str:
        if PdfReader is None:
            return ""

        try:
            reader = PdfReader(BytesIO(file_bytes))
            page_texts: List[str] = []
            for page in reader.pages:
                page_texts.append(page.extract_text() or "")
            return "\n".join(page_texts)
        except Exception:
            return ""

    def _extract_docx_text(self, file_bytes: bytes) -> str:
        if Document is None:
            return ""

        try:
            doc = Document(BytesIO(file_bytes))
            sections: List[str] = []

            for paragraph in doc.paragraphs:
                content = paragraph.text.strip()
                if content:
                    sections.append(content)

            for table in doc.tables:
                for row in table.rows:
                    row_cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
                    if row_cells:
                        sections.append(" | ".join(row_cells))

            return "\n".join(sections)
        except Exception:
            return ""

    def _decode_binary(self, file_bytes: bytes) -> str:
        encoding_candidates: Tuple[str, ...] = ("utf-8", "gb18030", "utf-16", "latin-1")
        best_text = ""
        best_score = -1.0

        for encoding in encoding_candidates:
            try:
                decoded = file_bytes.decode(encoding, errors="ignore")
            except Exception:
                continue

            cleaned = decoded.replace("\x00", " ").strip()
            if not cleaned:
                continue

            score = self._readability_score(cleaned)
            if score > best_score:
                best_score = score
                best_text = cleaned

        return best_text

    def _readability_score(self, text: str) -> float:
        if not text:
            return 0.0

        readable = sum(1 for char in text if self._is_readable_char(char))
        return readable / len(text)

    def _is_readable_char(self, char: str) -> bool:
        if char.isalnum():
            return True

        code = ord(char)
        if 0x4E00 <= code <= 0x9FFF:
            return True
        if 0x3000 <= code <= 0x303F:
            return True
        if 0xFF00 <= code <= 0xFFEF:
            return True

        return char in " \n\t,.;:-_()/[]{}"

    def _normalize_text(self, text: str) -> str:
        stripped = text.replace("\r\n", "\n").replace("\r", "\n")
        stripped = re.sub(r"[\t ]+", " ", stripped)
        stripped = re.sub(r"\n{3,}", "\n\n", stripped)
        return stripped.strip()


resume_text_extractor_service = ResumeTextExtractorService()
