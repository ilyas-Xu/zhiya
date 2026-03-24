from typing import Any, Dict, List

from pydantic import BaseModel, Field


class ResumeParseRequest(BaseModel):
    resume_file_id: int = Field(gt=0)


class ResumeParseTaskResponse(BaseModel):
    task_id: int
    task_type: str
    status: str
    trace_id: str | None


class ResumeParseResultResponse(BaseModel):
    task_id: int
    parse_status: str
    parsed_profile: Dict[str, Any]
    field_suggestions: List[Dict[str, Any]]
