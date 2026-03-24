from fastapi import APIRouter, Request

from app.core.response import success_response
from app.schemas.resume_parse import ResumeParseRequest
from app.services.resume_parse_service import resume_parse_service

router = APIRouter()


@router.post("/resume/parse", summary="Start resume parse task")
def start_resume_parse(request: Request, payload: ResumeParseRequest):
    data = resume_parse_service.start_parse(
        mock_student_id=request.state.mock_id,
        trace_id=request.state.trace_id,
        resume_file_id=payload.resume_file_id,
    )
    return success_response(data)


@router.get("/resume/parse/result/{task_id}", summary="Get resume parse result")
def get_resume_parse_result(request: Request, task_id: int):
    data = resume_parse_service.get_result(
        mock_student_id=request.state.mock_id,
        task_id=task_id,
    )
    return success_response(data)
