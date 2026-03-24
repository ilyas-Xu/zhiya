from fastapi import APIRouter, File, Form, Request, UploadFile

from app.core.errors import AppError
from app.core.response import success_response
from app.schemas.upload import FileUploadData, ResumeUploadData, UploadedByData
from app.services.upload_service import upload_service

router = APIRouter()


@router.post("/files/upload", summary="Generic file upload")
def upload_file(
    request: Request,
    file: UploadFile = File(...),
    category: str = Form("general"),
):
    record, _ = upload_service.store_file(
        upload_file=file,
        category=category,
        owner_role=request.state.mock_role,
        owner_id=request.state.mock_id,
    )
    payload = FileUploadData(
        file_id=record.file_id,
        file_name=record.file_name,
        content_type=record.content_type,
        size=record.size,
        category=record.category,
        storage_path=record.storage_path,
        uploaded_by=UploadedByData(role=record.owner_role, id=record.owner_id),
        created_at=record.created_at,
    )
    return success_response(payload.model_dump())


@router.post("/resume/upload", summary="Student resume upload")
def upload_resume(
    request: Request,
    file: UploadFile = File(...),
):
    if request.state.mock_role != "student":
        raise AppError(code="FORBIDDEN", message="student identity required", status_code=403)

    record, extension = upload_service.store_file(
        upload_file=file,
        category="resume",
        owner_role=request.state.mock_role,
        owner_id=request.state.mock_id,
    )
    payload = ResumeUploadData(
        resume_file_id=record.file_id,
        student_id=record.owner_id,
        file_name=record.file_name,
        file_type=extension,
        storage_path=record.storage_path,
        parse_status="uploaded",
        created_at=record.created_at,
    )
    return success_response(payload.model_dump(), status_code=201)
