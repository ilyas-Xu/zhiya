from typing import Any, Dict, List, Optional

from app.core.errors import AppError
from app.repositories.file_repository import file_repository
from app.repositories.resume_parse_repository import resume_parse_repository
from app.services.llm_resume_parser_service import llm_resume_parser_service
from app.services.resume_text_extractor_service import resume_text_extractor_service
from app.services.task_service import task_service


VALID_CONTACT_TYPES = {
    "\u624b\u673a\u53f7",
    "\u90ae\u7bb1",
    "\u5fae\u4fe1",
    "QQ",
}


class ResumeParseService:
    def start_parse(self, *, mock_student_id: int, trace_id: str, resume_file_id: int) -> Dict[str, Any]:
        file_record = file_repository.get(resume_file_id)
        if file_record is None:
            raise AppError(
                code="NOT_FOUND",
                message="resume file not found",
                status_code=404,
                details=[{"field": "resume_file_id", "reason": "file does not exist"}],
            )

        if file_record.owner_role != "student" or file_record.owner_id != mock_student_id:
            raise AppError(
                code="FORBIDDEN",
                message="resume file does not belong to current student",
                status_code=403,
                details=[{"field": "resume_file_id", "reason": "file ownership mismatch"}],
            )

        try:
            resume_text = resume_text_extractor_service.extract_text(file_record=file_record)
            parsed_profile = llm_resume_parser_service.parse_resume_text(
                resume_text=resume_text,
                file_name=file_record.file_name,
            )
            normalized_profile = self._normalize_profile(parsed_profile)
        except AppError:
            raise
        except Exception as exc:
            raise AppError(
                code="RESUME_PARSE_FAILED",
                message="resume parse failed",
                status_code=500,
                details=[{"field": "resume_file_id", "reason": str(exc)}],
            ) from exc

        task = task_service.create_task(
            task_type="resume_parse",
            task_params={"resume_file_id": resume_file_id, "student_id": mock_student_id},
            status="success",
            trace_id=trace_id,
        )

        suggestions = self._build_field_suggestions(normalized_profile)

        resume_parse_repository.save(
            task_id=task.task_id,
            resume_file_id=resume_file_id,
            student_id=mock_student_id,
            parse_status="parsed",
            parsed_profile=normalized_profile,
            field_suggestions=suggestions,
        )

        return {
            "task_id": task.task_id,
            "task_type": task.task_type,
            "status": task.status,
            "trace_id": task.trace_id,
        }

    def get_result(self, *, mock_student_id: int, task_id: int) -> Dict[str, Any]:
        record = resume_parse_repository.get(task_id)
        if record is None:
            raise AppError(
                code="NOT_FOUND",
                message="parse result not found",
                status_code=404,
                details=[{"field": "task_id", "reason": "parse result does not exist"}],
            )

        if record.student_id != mock_student_id:
            raise AppError(
                code="FORBIDDEN",
                message="parse result does not belong to current student",
                status_code=403,
                details=[{"field": "task_id", "reason": "result ownership mismatch"}],
            )

        return {
            "task_id": record.task_id,
            "parse_status": record.parse_status,
            "parsed_profile": record.parsed_profile,
            "field_suggestions": record.field_suggestions,
        }

    def _normalize_profile(self, parsed_profile: Dict[str, Any]) -> Dict[str, Any]:
        optional_fields = (
            parsed_profile.get("optional_fields")
            if isinstance(parsed_profile.get("optional_fields"), dict)
            else {}
        )

        normalized_optional: Dict[str, List[str]] = {}
        for key in ["skills", "projects", "internships", "certificates", "awards", "researches"]:
            values = optional_fields.get(key)
            if not isinstance(values, list):
                normalized_optional[key] = []
                continue
            normalized_optional[key] = [str(item).strip() for item in values if str(item).strip()]

        contacts = parsed_profile.get("contacts") if isinstance(parsed_profile.get("contacts"), list) else []
        normalized_contacts: List[Dict[str, Any]] = []
        for item in contacts:
            if not isinstance(item, dict):
                continue
            contact_type = str(item.get("contact_type", "")).strip()
            contact_value = str(item.get("contact_value", "")).strip()
            if contact_type not in VALID_CONTACT_TYPES:
                continue
            if not contact_value:
                continue
            normalized_contacts.append(
                {
                    "contact_type": contact_type,
                    "contact_value": contact_value,
                    "is_primary": bool(item.get("is_primary", False)),
                }
            )

        if normalized_contacts and not any(item["is_primary"] for item in normalized_contacts):
            normalized_contacts[0]["is_primary"] = True

        age = self._to_int_or_none(parsed_profile.get("age"))
        if age is not None and (age < 15 or age > 49):
            age = None

        gpa_value = self._to_float_or_none(parsed_profile.get("gpa_value"))
        gpa_scale = self._to_float_or_none(parsed_profile.get("gpa_scale"))
        if gpa_scale not in (4.0, 5.0):
            gpa_scale = None

        normalized = {
            "name": str(parsed_profile.get("name", "") or "").strip(),
            "age": age,
            "school_name": str(parsed_profile.get("school_name", "") or "").strip(),
            "degree_level": str(parsed_profile.get("degree_level", "") or "").strip(),
            "major": str(parsed_profile.get("major", "") or "").strip(),
            "gpa_value": gpa_value,
            "gpa_scale": gpa_scale,
            "contacts": normalized_contacts,
            "optional_fields": normalized_optional,
        }
        return normalized

    def _build_field_suggestions(self, parsed_profile: Dict[str, Any]) -> List[Dict[str, str]]:
        suggestions: List[Dict[str, str]] = []

        major = str(parsed_profile.get("major", "") or "").strip()
        if major:
            suggestions.append(
                {
                    "field": "major",
                    "current_value": "",
                    "suggested_value": major,
                }
            )

        skills = parsed_profile.get("optional_fields", {}).get("skills", [])
        if isinstance(skills, list) and skills:
            merged_skills = ",".join(str(item).strip() for item in skills if str(item).strip())
            if merged_skills:
                suggestions.append(
                    {
                        "field": "skills",
                        "current_value": "",
                        "suggested_value": merged_skills,
                    }
                )

        return suggestions

    def _to_int_or_none(self, value: Any) -> Optional[int]:
        try:
            if value is None:
                return None
            if isinstance(value, str) and not value.strip():
                return None
            return int(float(str(value)))
        except Exception:
            return None

    def _to_float_or_none(self, value: Any) -> Optional[float]:
        try:
            if value is None:
                return None
            if isinstance(value, str) and not value.strip():
                return None
            return round(float(value), 2)
        except Exception:
            return None


resume_parse_service = ResumeParseService()
