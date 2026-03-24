from typing import Any, List, Optional

from pydantic import BaseModel


class ErrorDetail(BaseModel):
    field: str
    reason: str


class SuccessEnvelope(BaseModel):
    code: str
    message: str
    data: Any
    trace_id: Optional[str]


class ErrorEnvelope(BaseModel):
    code: str
    message: str
    details: List[ErrorDetail]
    trace_id: Optional[str]
