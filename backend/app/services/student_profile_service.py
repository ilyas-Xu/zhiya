from typing import Dict, List, Tuple

from app.core.errors import AppError
from app.repositories.student_profile_repository import (
    StudentProfileRecord,
    student_profile_repository,
)
from app.schemas.student_profile import StudentProfileSaveRequest


REQUIRED_COMPLETENESS_WEIGHTS = {
    "name": 15,
    "age": 10,
    "contacts": 10,
    "school_name": 15,
    "degree_level": 10,
    "major": 10,
    "gpa_value": 10,
}

OPTIONAL_COMPLETENESS_WEIGHTS = {
    "skills": 4,
    "certificates": 3,
    "awards": 3,
    "projects": 4,
    "internships": 4,
    "researches": 2,
}


class StudentProfileService:
    def save_profile(self, *, mock_student_id: int, payload: StudentProfileSaveRequest) -> StudentProfileRecord:
        if mock_student_id != payload.student_id:
            raise AppError(
                code="FORBIDDEN",
                message="student_id must match mock identity",
                status_code=403,
                details=[
                    {
                        "field": "student_id",
                        "reason": "request body student_id does not match X-Mock-Student-Id",
                    }
                ],
            )

        return student_profile_repository.upsert(student_id=payload.student_id, profile_data=payload.model_dump())

    def generate_profile(
        self,
        *,
        mock_student_id: int,
        student_id: int,
    ) -> Tuple[StudentProfileRecord, int]:
        if mock_student_id != student_id:
            raise AppError(
                code="FORBIDDEN",
                message="student_id must match mock identity",
                status_code=403,
                details=[
                    {
                        "field": "student_id",
                        "reason": "request body student_id does not match X-Mock-Student-Id",
                    }
                ],
            )

        record = student_profile_repository.get(student_id)
        if record is None:
            raise AppError(
                code="NOT_FOUND",
                message="student profile not found",
                status_code=404,
                details=[{"field": "student_id", "reason": "profile must be saved before generate"}],
            )

        profile = StudentProfileSaveRequest.model_validate(record.profile_data)

        completeness_score = self._calculate_completeness(profile)
        competitiveness_score, competitiveness_breakdown = self._calculate_competitiveness(profile)

        tags = self._build_tags(profile, competitiveness_score)
        updated_record = student_profile_repository.set_generated(
            student_id=student_id,
            completeness_score=completeness_score,
            competitiveness_score=competitiveness_score,
            competitiveness_breakdown=competitiveness_breakdown,
            tags=tags,
            embedding_version="mock-embedding-v1",
        )
        history = student_profile_repository.append_history(
            student_id=student_id,
            profile_version=updated_record.profile_version,
            completeness_score=completeness_score,
            competitiveness_score=competitiveness_score,
            competitiveness_breakdown=competitiveness_breakdown,
        )
        return updated_record, history.history_id

    def get_histories(self, *, mock_student_id: int, page: int, page_size: int) -> Dict:
        return student_profile_repository.list_histories(
            student_id=mock_student_id,
            page=page,
            page_size=page_size,
        )

    def _calculate_completeness(self, profile: StudentProfileSaveRequest) -> int:
        # 意向类别为必填项，固定计 10 分。
        required_score = 10 if profile.intent_category_ids else 0

        if profile.name:
            required_score += REQUIRED_COMPLETENESS_WEIGHTS["name"]
        if profile.age:
            required_score += REQUIRED_COMPLETENESS_WEIGHTS["age"]
        if profile.contacts:
            required_score += REQUIRED_COMPLETENESS_WEIGHTS["contacts"]
        if profile.school_name:
            required_score += REQUIRED_COMPLETENESS_WEIGHTS["school_name"]
        if profile.degree_level:
            required_score += REQUIRED_COMPLETENESS_WEIGHTS["degree_level"]
        if profile.major:
            required_score += REQUIRED_COMPLETENESS_WEIGHTS["major"]
        if profile.gpa_value is not None:
            required_score += REQUIRED_COMPLETENESS_WEIGHTS["gpa_value"]

        optional_score = 0
        optional_fields = profile.optional_fields or {}
        for key, weight in OPTIONAL_COMPLETENESS_WEIGHTS.items():
            value = optional_fields.get(key)
            if value:
                optional_score += weight

        return min(100, required_score + optional_score)

    def _calculate_competitiveness(self, profile: StudentProfileSaveRequest) -> Tuple[int, Dict[str, int]]:
        degree_score_map = {
            "大专以下": 2,
            "大专": 4,
            "本科": 6,
            "硕士": 8,
            "博士及以上": 10,
        }
        degree_score = degree_score_map.get(profile.degree_level, 0)

        gpa_score = self._calculate_gpa_score(profile.gpa_value, profile.gpa_scale)
        base = degree_score + gpa_score

        optional_fields = profile.optional_fields or {}
        skills_count = len(optional_fields.get("skills") or [])
        certificates_count = len(optional_fields.get("certificates") or [])
        internships_count = len(optional_fields.get("internships") or [])
        projects_count = len(optional_fields.get("projects") or [])
        awards_count = len(optional_fields.get("awards") or [])

        skill = min(30, skills_count * 6)
        cert = min(10, certificates_count * 3)
        practice = min(25, internships_count * 7 + projects_count * 5)
        quality = min(10, awards_count * 2 + 4)
        intent = 10 if profile.intent_category_ids else 0

        breakdown = {
            "base": base,
            "skill": skill,
            "cert": cert,
            "practice": practice,
            "quality": quality,
            "intent": intent,
        }
        total = min(100, sum(breakdown.values()))
        return total, breakdown

    def _calculate_gpa_score(self, gpa_value: float | None, gpa_scale: float | None) -> int:
        if gpa_value is None:
            return 0

        if gpa_scale is None:
            gpa_scale = 5.0 if gpa_value > 4.0 else 4.0

        gpa_norm = gpa_value / gpa_scale if gpa_scale else 0

        if gpa_norm < 0.50:
            return 1
        if gpa_norm < 0.65:
            return 2
        if gpa_norm < 0.75:
            return 3
        if gpa_norm < 0.85:
            return 4
        return 5

    def _build_tags(self, profile: StudentProfileSaveRequest, competitiveness_score: int) -> List[str]:
        tags: List[str] = []
        tags.extend(profile.optional_fields.get("skills") or [])
        tags.extend([f"intent_{item}" for item in profile.intent_category_ids])

        if competitiveness_score >= 80:
            tags.append("竞争力较强")
        elif competitiveness_score >= 60:
            tags.append("竞争力中等")
        else:
            tags.append("竞争力待提升")

        seen = set()
        deduped: List[str] = []
        for item in tags:
            if item in seen:
                continue
            seen.add(item)
            deduped.append(item)
        return deduped


student_profile_service = StudentProfileService()
