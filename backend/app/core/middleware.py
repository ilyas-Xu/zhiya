import logging
import uuid
from typing import Optional, Tuple

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

from app.core.config import settings
from app.core.response import error_response
from app.core.request_context import trace_id_var


logger = logging.getLogger(__name__)


class TraceIDMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next) -> Response:
        trace_id = request.headers.get("X-Trace-Id") or uuid.uuid4().hex
        token = trace_id_var.set(trace_id)
        request.state.trace_id = trace_id

        try:
            response = await call_next(request)
        finally:
            trace_id_var.reset(token)

        response.headers["X-Trace-Id"] = trace_id
        logger.info(
            "request_completed",
            extra={
                "method": request.method,
                "path": request.url.path,
                "status_code": response.status_code,
                "trace_id": trace_id,
            },
        )
        return response


class MockIdentityMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next) -> Response:
        # CORS 预检请求必须在身份校验前放行，否则浏览器会因为缺少允许头而拦截。
        if request.method.upper() == "OPTIONS":
            return await call_next(request)

        requirement = self._resolve_requirement(request.url.path)
        if requirement is None:
            return await call_next(request)

        student_id = request.headers.get("X-Mock-Student-Id")
        admin_id = request.headers.get("X-Mock-Admin-Id")

        if student_id and admin_id:
            return error_response(
                code="MOCK_HEADER_CONFLICT",
                message="student and admin mock headers cannot be provided together",
                status_code=400,
                details=[
                    {
                        "field": "mock_headers",
                        "reason": "only one mock header is allowed per request",
                    }
                ],
            )

        parsed_student_id, student_error = self._parse_positive_int(student_id, "X-Mock-Student-Id")
        if student_error is not None:
            return student_error

        parsed_admin_id, admin_error = self._parse_positive_int(admin_id, "X-Mock-Admin-Id")
        if admin_error is not None:
            return admin_error

        if requirement == "student":
            if parsed_student_id is None:
                return self._missing_header("X-Mock-Student-Id")
            request.state.mock_role = "student"
            request.state.mock_id = parsed_student_id
        elif requirement == "admin":
            if parsed_admin_id is None:
                return self._missing_header("X-Mock-Admin-Id")
            request.state.mock_role = "admin"
            request.state.mock_id = parsed_admin_id
        else:
            if parsed_student_id is None and parsed_admin_id is None:
                return error_response(
                    code="MOCK_HEADER_REQUIRED",
                    message="a mock identity header is required",
                    status_code=400,
                    details=[
                        {
                            "field": "mock_headers",
                            "reason": "provide either X-Mock-Student-Id or X-Mock-Admin-Id",
                        }
                    ],
                )

            request.state.mock_role = "student" if parsed_student_id is not None else "admin"
            request.state.mock_id = parsed_student_id if parsed_student_id is not None else parsed_admin_id

        return await call_next(request)

    def _resolve_requirement(self, path: str) -> Optional[str]:
        public_paths = {
            "/",
            f"{settings.api_v1_prefix}/health",
            f"{settings.api_v1_prefix}/openapi.json",
            f"{settings.api_v1_prefix}/docs",
            f"{settings.api_v1_prefix}/redoc",
        }
        if path in public_paths:
            return None
        if path.startswith(f"{settings.api_v1_prefix}/admin"):
            return "admin"
        if path.startswith(f"{settings.api_v1_prefix}/tasks"):
            return "either"
        if path.startswith(f"{settings.api_v1_prefix}/files"):
            return "either"
        if path.startswith(f"{settings.api_v1_prefix}/resume"):
            return "student"
        if path.startswith(f"{settings.api_v1_prefix}/student"):
            return "student"
        if path.startswith(f"{settings.api_v1_prefix}/match"):
            return "student"
        if path.startswith(f"{settings.api_v1_prefix}/report"):
            return "student"
        return None

    def _parse_positive_int(
        self,
        raw_value: Optional[str],
        header_name: str,
    ) -> Tuple[Optional[int], Optional[Response]]:
        if raw_value is None:
            return None, None
        try:
            parsed_value = int(raw_value)
        except ValueError:
            return None, error_response(
                code="MOCK_HEADER_INVALID",
                message="mock header must be a positive integer",
                status_code=400,
                details=[{"field": header_name, "reason": "value must be an integer"}],
            )
        if parsed_value <= 0:
            return None, error_response(
                code="MOCK_HEADER_INVALID",
                message="mock header must be a positive integer",
                status_code=400,
                details=[{"field": header_name, "reason": "value must be greater than 0"}],
            )
        return parsed_value, None

    def _missing_header(self, header_name: str) -> Response:
        return error_response(
            code="MOCK_HEADER_REQUIRED",
            message="mock identity header is required",
            status_code=400,
            details=[{"field": header_name, "reason": "header is required for this endpoint"}],
        )
