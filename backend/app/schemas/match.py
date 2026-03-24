from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field, field_validator


class MatchRunRequest(BaseModel):
    student_id: int = Field(gt=0)
    top_k: int = Field(default=10, ge=1, le=20)

    @field_validator("top_k")
    @classmethod
    def validate_top_k(cls, value: int) -> int:
        if value != 10:
            raise ValueError("top_k is fixed to 10 in current mock stage")
        return value


class MatchRunResponse(BaseModel):
    task_id: int
    task_type: str
    status: str
    trace_id: Optional[str]
    match_id: int


class MatchResultResponse(BaseModel):
    id: int
    student_id: int
    intent_category_id: int
    overall_score: int
    dimension_scores: Dict[str, int]
    gap_analysis: Dict[str, Any]
    advice: Dict[str, List[str]]
    top_jobs: List[Dict[str, Any]]
    created_at: str
