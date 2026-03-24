from fastapi import APIRouter, Query, Request

from app.core.response import success_response
from app.schemas.student_profile import (
    StudentProfileGenerateRequest,
    StudentProfileGenerateResponse,
    StudentProfileSaveRequest,
    StudentProfileSaveResponse,
)
from app.services.student_profile_service import student_profile_service

router = APIRouter()


@router.put("/student/profile", summary="Save student profile")
def save_student_profile(request: Request, payload: StudentProfileSaveRequest):
    record = student_profile_service.save_profile(mock_student_id=request.state.mock_id, payload=payload)
    response = StudentProfileSaveResponse(
        student_id=record.student_id,
        profile_version=record.profile_version,
        updated_at=record.updated_at,
    )
    return success_response(response.model_dump())


@router.post("/student/profile/generate", summary="Generate student profile score and embedding")
def generate_student_profile(request: Request, payload: StudentProfileGenerateRequest):
    record, history_id = student_profile_service.generate_profile(
        mock_student_id=request.state.mock_id,
        student_id=payload.student_id,
    )
    response = StudentProfileGenerateResponse(
        student_id=record.student_id,
        profile_version=record.profile_version,
        completeness_score=record.completeness_score or 0,
        competitiveness_score=record.competitiveness_score or 0,
        competitiveness_breakdown=record.competitiveness_breakdown,
        tags=record.tags,
        embedding_version=record.embedding_version or "mock-embedding-v1",
        score_history_id=history_id,
        updated_at=record.updated_at,
    )
    return success_response(response.model_dump())


@router.get("/student/profile/score-histories", summary="List student score histories")
def list_student_score_histories(
    request: Request,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
):
    payload = student_profile_service.get_histories(
        mock_student_id=request.state.mock_id,
        page=page,
        page_size=page_size,
    )
    return success_response(payload)
