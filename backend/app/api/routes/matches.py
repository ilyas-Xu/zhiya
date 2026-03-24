from fastapi import APIRouter, Request

from app.core.response import success_response
from app.schemas.match import MatchResultResponse, MatchRunRequest, MatchRunResponse
from app.services.match_service import match_service

router = APIRouter()


@router.post("/match/run", summary="Run controllable mock match task")
def run_match(request: Request, payload: MatchRunRequest):
    _, task_payload = match_service.run_match(
        mock_student_id=request.state.mock_id,
        trace_id=request.state.trace_id,
        student_id=payload.student_id,
        top_k=payload.top_k,
    )
    response = MatchRunResponse.model_validate(task_payload)
    return success_response(response.model_dump())


@router.get("/match/{match_id}", summary="Get mock match result")
def get_match_result(request: Request, match_id: int):
    record = match_service.get_match_result(
        mock_student_id=request.state.mock_id,
        match_id=match_id,
    )
    payload = MatchResultResponse(
        id=record.id,
        student_id=record.student_id,
        intent_category_id=record.intent_category_id,
        overall_score=record.overall_score,
        dimension_scores=record.dimension_scores,
        gap_analysis=record.gap_analysis,
        advice=record.advice,
        top_jobs=record.top_jobs,
        created_at=record.created_at,
    )
    return success_response(payload.model_dump())
