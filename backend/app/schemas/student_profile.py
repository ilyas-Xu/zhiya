from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field, field_validator, model_validator


DEGREE_ORDER = {
    "\u5927\u4e13\u4ee5\u4e0b": 1,
    "\u5927\u4e13": 2,
    "\u672c\u79d1": 3,
    "\u7855\u58eb": 4,
    "\u535a\u58eb\u53ca\u4ee5\u4e0a": 5,
}

CONTACT_TYPES = {"\u624b\u673a\u53f7", "\u90ae\u7bb1", "\u5fae\u4fe1", "QQ"}


class StudentContact(BaseModel):
    contact_type: str
    contact_value: str = Field(min_length=1, max_length=255)
    is_primary: bool

    @field_validator("contact_type")
    @classmethod
    def validate_contact_type(cls, value: str) -> str:
        if value not in CONTACT_TYPES:
            raise ValueError("contact_type must be one of \u624b\u673a\u53f7/\u90ae\u7bb1/\u5fae\u4fe1/QQ")
        return value


class StudentProfileSaveRequest(BaseModel):
    student_id: int = Field(gt=0)
    name: str = Field(min_length=1, max_length=100)
    age: int = Field(ge=15, le=49)
    school_name: str = Field(min_length=1, max_length=255)
    degree_level: str
    major: str = Field(min_length=1, max_length=100)
    gpa_value: Optional[float] = Field(default=None, ge=0.0, le=5.0)
    gpa_scale: Optional[float] = Field(default=None)
    contacts: List[StudentContact] = Field(min_length=1, max_length=5)
    intent_category_ids: List[int] = Field(min_length=1, max_length=5)
    current_city: str = Field(min_length=1, max_length=100)
    local_only: bool
    expected_salary_min_month: Optional[int] = Field(default=None, gt=0)
    expected_salary_max_month: Optional[int] = Field(default=None, gt=0)
    optional_fields: Dict[str, Any] = Field(default_factory=dict)

    @field_validator("degree_level")
    @classmethod
    def validate_degree_level(cls, value: str) -> str:
        if value not in DEGREE_ORDER:
            raise ValueError("degree_level is invalid")
        return value

    @field_validator("gpa_scale")
    @classmethod
    def validate_gpa_scale(cls, value: Optional[float]) -> Optional[float]:
        if value is None:
            return value
        if value not in {4.0, 5.0}:
            raise ValueError("gpa_scale must be 4.0 or 5.0")
        return value

    @field_validator("intent_category_ids")
    @classmethod
    def validate_intent_category_ids(cls, values: List[int]) -> List[int]:
        if any(item <= 0 for item in values):
            raise ValueError("intent_category_ids must contain positive integers")
        if len(set(values)) != len(values):
            raise ValueError("intent_category_ids cannot contain duplicates")
        return values

    @model_validator(mode="after")
    def validate_primary_contact_and_salary(self) -> "StudentProfileSaveRequest":
        primary_count = sum(1 for contact in self.contacts if contact.is_primary)
        if primary_count != 1:
            raise ValueError("contacts must contain exactly one primary contact")

        if self.expected_salary_min_month is not None and self.expected_salary_max_month is not None:
            if self.expected_salary_min_month > self.expected_salary_max_month:
                raise ValueError("expected_salary_min_month cannot be greater than expected_salary_max_month")

        return self


class StudentProfileSaveResponse(BaseModel):
    student_id: int
    profile_version: str
    updated_at: str


class StudentProfileGenerateRequest(BaseModel):
    student_id: int = Field(gt=0)


class StudentProfileGenerateResponse(BaseModel):
    student_id: int
    profile_version: str
    completeness_score: int
    competitiveness_score: int
    competitiveness_breakdown: Dict[str, int]
    tags: List[str]
    embedding_version: str
    score_history_id: int
    updated_at: str


class StudentScoreHistoryItem(BaseModel):
    history_id: int
    profile_version: str
    completeness_score: int
    competitiveness_score: int
    competitiveness_breakdown: Dict[str, int]
    created_at: str


class StudentScoreHistoryPage(BaseModel):
    items: List[StudentScoreHistoryItem]
    total: int
    page: int
    page_size: int
