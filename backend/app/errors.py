"""Error hierarchy and the single JSON error envelope (contracts/api.md)."""

from __future__ import annotations

import logging
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.logging_config import request_id_var

logger = logging.getLogger("app.errors")


class AppError(Exception):
    status_code: int = 500
    code: str = "INTERNAL_ERROR"
    default_message: str = "Something went wrong. Please try again."

    def __init__(
        self,
        message: str | None = None,
        *,
        details: list[dict[str, str]] | None = None,
        headers: dict[str, str] | None = None,
    ) -> None:
        self.message = message or self.default_message
        self.details = details or []
        self.headers = headers or {}
        super().__init__(self.message)


class InvalidRequest(AppError):
    status_code, code = 400, "INVALID_REQUEST"
    default_message = "The request is malformed."


class ValidationFailed(AppError):
    status_code, code = 422, "VALIDATION_ERROR"
    default_message = "Request validation failed."


class NotFound(AppError):
    status_code, code = 404, "NOT_FOUND"
    default_message = "Resource not found."


class CampaignNotFound(AppError):
    status_code, code = 404, "CAMPAIGN_NOT_FOUND"
    default_message = "Unknown campaign."


class MethodNotAllowed(AppError):
    status_code, code = 405, "METHOD_NOT_ALLOWED"
    default_message = "Method not allowed."


class SessionExpired(AppError):
    status_code, code = 409, "SESSION_EXPIRED"
    default_message = (
        "This conversation is no longer available on the server. Earlier campaign "
        "buttons have expired."
    )


class CampaignNotSent(AppError):
    status_code, code = 409, "CAMPAIGN_NOT_SENT"
    default_message = "That campaign was not sent in this conversation."


class AlreadyResponded(AppError):
    status_code, code = 409, "ALREADY_RESPONDED"
    default_message = "This campaign message has already been answered."


class CampaignMismatch(AppError):
    status_code, code = 409, "CAMPAIGN_MISMATCH"
    default_message = "The message does not belong to that campaign."


class PayloadTooLarge(AppError):
    status_code, code = 413, "PAYLOAD_TOO_LARGE"
    default_message = "Request body is too large."


class RateLimited(AppError):
    status_code, code = 429, "RATE_LIMITED"
    default_message = "Too many requests. Please wait a few seconds."

    def __init__(self, retry_after_seconds: int) -> None:
        super().__init__(
            details=[{"field": "retry_after_seconds", "issue": str(retry_after_seconds)}],
            headers={"Retry-After": str(retry_after_seconds)},
        )
        self.retry_after_seconds = retry_after_seconds


class ServiceUnavailable(AppError):
    status_code, code = 503, "SERVICE_UNAVAILABLE"
    default_message = "The service is not ready."


def error_body(
    code: str, message: str, details: list[dict[str, str]] | None = None
) -> dict[str, Any]:
    body: dict[str, Any] = {
        "error": {"code": code, "message": message, "request_id": request_id_var.get()}
    }
    if details:
        body["error"]["details"] = details
    return body


def error_response(err: AppError) -> JSONResponse:
    return JSONResponse(
        status_code=err.status_code,
        content=error_body(err.code, err.message, err.details),
        headers=err.headers,
    )


_ISSUE_MAP = {
    "uuid_parsing": "invalid_uuid",
    "uuid_type": "invalid_uuid",
    "uuid_version": "invalid_uuid",
    "string_too_short": "too_short",
    "string_too_long": "too_long",
    "missing": "required",
    "literal_error": "invalid_value",
    "enum": "invalid_value",
    "string_pattern_mismatch": "invalid_format",
    "extra_forbidden": "not_allowed",
    "string_type": "invalid_type",
}


def _field_name(loc: tuple[Any, ...]) -> str:
    parts = [str(p) for p in loc if p not in ("body", "path", "query")]
    return ".".join(parts) or "body"


async def _validation_handler(_: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, RequestValidationError)
    errors = exc.errors()
    types = {e.get("type") for e in errors}
    if "json_invalid" in types or "exactly_one_of" in types or "model_attributes_type" in types:
        message = (
            "Provide exactly one of 'message' or 'action'."
            if "exactly_one_of" in types
            else "The request body is not valid JSON."
        )
        return error_response(InvalidRequest(message))
    details = [
        {
            "field": _field_name(tuple(e.get("loc", ()))),
            "issue": _ISSUE_MAP.get(e["type"], e["type"]),
        }
        for e in errors
    ]
    first = details[0]
    message = f"{first['field']} is invalid ({first['issue']})."
    if first["field"] == "message" and first["issue"] in ("too_short", "too_long"):
        message = "message must be between 1 and 2000 characters."
    return error_response(ValidationFailed(message, details=details))


async def _app_error_handler(_: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, AppError)
    return error_response(exc)


async def _http_error_handler(_: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, StarletteHTTPException)
    if exc.status_code == 404:
        return error_response(NotFound())
    if exc.status_code == 405:
        return error_response(MethodNotAllowed())
    err = AppError(str(exc.detail) if exc.status_code < 500 else None)
    err.status_code = exc.status_code
    err.code = "INVALID_REQUEST" if exc.status_code < 500 else "INTERNAL_ERROR"
    return error_response(err)


def install_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(RequestValidationError, _validation_handler)
    app.add_exception_handler(AppError, _app_error_handler)
    app.add_exception_handler(StarletteHTTPException, _http_error_handler)
