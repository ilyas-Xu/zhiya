from typing import Any, Dict, List, Optional

from fastapi.responses import JSONResponse

from app.core.request_context import trace_id_var


def success_payload(data: Any, message: str = "success") -> Dict[str, Any]:
    return {
        "code": "OK",
        "message": message,
        "data": data,
        "trace_id": trace_id_var.get(),
    }


def error_payload(
    code: str,
    message: str,
    details: Optional[List[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    return {
        "code": code,
        "message": message,
        "details": details or [],
        "trace_id": trace_id_var.get(),
    }


def success_response(data: Any, status_code: int = 200) -> JSONResponse:
    return JSONResponse(status_code=status_code, content=success_payload(data))


def error_response(
    *,
    code: str,
    message: str,
    status_code: int,
    details: Optional[List[Dict[str, Any]]] = None,
) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content=error_payload(code=code, message=message, details=details),
    )
