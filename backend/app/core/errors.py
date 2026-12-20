"""Typed domain exceptions and consistent JSON error envelope helpers."""

import logging
from typing import Any

from fastapi import HTTPException, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.core.config import get_settings

logger = logging.getLogger(__name__)


class AppError(Exception):
    """Base domain error mapped to a predictable JSON error envelope."""

    def __init__(
        self,
        code: str,
        message: str,
        status_code: int = status.HTTP_400_BAD_REQUEST,
        details: Any = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code
        self.details = details


class NotFoundError(AppError):
    def __init__(self, message: str = "Resource not found.") -> None:
        super().__init__("NOT_FOUND", message, status.HTTP_404_NOT_FOUND)


class ConflictError(AppError):
    def __init__(self, message: str = "Action conflicts with current state.") -> None:
        super().__init__("CONFLICT", message, status.HTTP_409_CONFLICT)


class ForbiddenError(AppError):
    def __init__(self, message: str = "You do not have permission for this action.") -> None:
        super().__init__("FORBIDDEN", message, status.HTTP_403_FORBIDDEN)


class BadRequestError(AppError):
    def __init__(self, message: str = "Invalid request.") -> None:
        super().__init__("BAD_REQUEST", message, status.HTTP_400_BAD_REQUEST)


def _cors_headers_for_request(request: Request | None) -> dict[str, str]:
    """Ensure browser can read error JSON instead of masking 500s as 'Failed to fetch'."""
    if request is None:
        return {}
    origin = request.headers.get("origin")
    if origin and origin in get_settings().cors_origin_list:
        return {
            "Access-Control-Allow-Origin": origin,
            "Access-Control-Allow-Headers": "Content-Type, Authorization",
            "Access-Control-Allow-Methods": "GET, POST, PUT, PATCH, DELETE, OPTIONS",
        }
    return {}


def error_response(
    status_code: int,
    code: str,
    message: str,
    details: Any = None,
    request: Request | None = None,
) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        headers=_cors_headers_for_request(request),
        content={
            "error": {
                "code": code,
                "message": message,
                "details": details,
            }
        },
    )


async def app_error_handler(request: Request, exc: AppError) -> JSONResponse:
    return error_response(exc.status_code, exc.code, exc.message, exc.details, request=request)


async def http_error_handler(request: Request, exc: HTTPException) -> JSONResponse:
    return error_response(exc.status_code, "HTTP_ERROR", str(exc.detail), request=request)


async def validation_error_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    safe_details = [
        {"loc": list(e.get("loc", [])), "msg": e.get("msg", "Invalid value")}
        for e in exc.errors()
    ]
    return error_response(
        status.HTTP_422_UNPROCESSABLE_ENTITY,
        "VALIDATION_ERROR",
        "Request validation failed.",
        safe_details,
        request=request,
    )


async def unhandled_error_handler(request: Request, exc: Exception) -> JSONResponse:
    logger.exception("Unhandled error on %s %s: %s", request.method, request.url.path, exc)
    return error_response(
        status.HTTP_500_INTERNAL_SERVER_ERROR,
        "INTERNAL_ERROR",
        "An unexpected server error occurred.",
        request=request,
    )
