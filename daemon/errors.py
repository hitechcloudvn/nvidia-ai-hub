"""Structured API error payloads for NVIDIA AI Hub.

Every API failure is normalized into a consistent envelope:

    {
        "error": {"code": "...", "message": "...", "detail": ...},
        "detail": "..."   # kept for backward compatibility with older clients
    }
"""

from typing import Any

from fastapi import HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException


class ApiError(HTTPException):
    """Domain error with a stable machine-readable code."""

    def __init__(
        self,
        status_code: int,
        code: str,
        message: str,
        detail: Any = None,
        headers: dict | None = None,
    ) -> None:
        self.code = code
        self.message = message
        self.structured_detail = detail
        super().__init__(status_code=status_code, detail=message, headers=headers)


_ERROR_STATUS_CODES = {
    400: "bad_request",
    401: "unauthorized",
    403: "forbidden",
    404: "not_found",
    409: "conflict",
    422: "validation_error",
    429: "too_many_requests",
    500: "internal_error",
    502: "upstream_error",
    503: "service_unavailable",
}


def _code_for_status(status_code: int) -> str:
    return _ERROR_STATUS_CODES.get(status_code, f"http_{status_code}")


def error_payload(code: str, message: str, detail: Any = None) -> dict:
    return {
        "error": {
            "code": code,
            "message": message,
            "detail": detail,
        },
        "detail": message,
    }


async def api_error_handler(request: Request, exc: ApiError) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content=error_payload(exc.code, exc.message, exc.structured_detail),
        headers=exc.headers,
    )


async def http_exception_handler(request: Request, exc: HTTPException) -> JSONResponse:
    detail = exc.detail
    message = detail if isinstance(detail, str) else "Request failed"
    structured = detail if not isinstance(detail, str) else None
    return JSONResponse(
        status_code=exc.status_code,
        content=error_payload(_code_for_status(exc.status_code), message, structured),
        headers=getattr(exc, "headers", None),
    )


async def validation_error_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    return JSONResponse(
        status_code=422,
        content=error_payload(
            "validation_error",
            "Request payload failed validation",
            exc.errors(),
        ),
    )


async def unhandled_error_handler(request: Request, exc: Exception) -> JSONResponse:
    return JSONResponse(
        status_code=500,
        content=error_payload("internal_error", "Internal server error", str(exc)),
    )


def register_error_handlers(app) -> None:
    app.add_exception_handler(ApiError, api_error_handler)
    app.add_exception_handler(StarletteHTTPException, http_exception_handler)
    app.add_exception_handler(RequestValidationError, validation_error_handler)
    app.add_exception_handler(Exception, unhandled_error_handler)
