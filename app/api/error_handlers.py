"""Turns every exception into the one ErrorResponse shape.

Request bodies are decoded and validated by FastAPI before an endpoint runs. A mismatch
raises RequestValidationError, which lands here, so endpoints only ever see valid input.
"""

import logging
from collections.abc import Mapping, Sequence
from http import HTTPStatus

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from app.api.schemas.errors import ErrorBody, ErrorResponse, FieldViolationBody
from app.errors import AppError, ErrorCode, FieldViolation, InvalidArgumentError

logger = logging.getLogger(__name__)

# The standard gRPC to HTTP mapping.
HTTP_STATUS: Mapping[ErrorCode, HTTPStatus] = {
    ErrorCode.INVALID_ARGUMENT: HTTPStatus.BAD_REQUEST,
    ErrorCode.FAILED_PRECONDITION: HTTPStatus.BAD_REQUEST,
    ErrorCode.UNAUTHENTICATED: HTTPStatus.UNAUTHORIZED,
    ErrorCode.PERMISSION_DENIED: HTTPStatus.FORBIDDEN,
    ErrorCode.NOT_FOUND: HTTPStatus.NOT_FOUND,
    ErrorCode.ALREADY_EXISTS: HTTPStatus.CONFLICT,
    ErrorCode.INTERNAL: HTTPStatus.INTERNAL_SERVER_ERROR,
    ErrorCode.UNAVAILABLE: HTTPStatus.SERVICE_UNAVAILABLE,
}


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def on_app_error(_: Request, exc: AppError) -> JSONResponse:
        violations = exc.violations if isinstance(exc, InvalidArgumentError) else ()
        headers = {"WWW-Authenticate": "Bearer"} if exc.code is ErrorCode.UNAUTHENTICATED else None
        return _render(HTTP_STATUS[exc.code], exc.code, exc.message, violations, headers)

    @app.exception_handler(RequestValidationError)
    async def on_validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
        violations = [
            FieldViolation(_field_path(error["loc"]), error["msg"]) for error in exc.errors()
        ]
        return await on_app_error(request, InvalidArgumentError(violations))

    @app.exception_handler(HTTPException)
    async def on_http_exception(request: Request, exc: HTTPException) -> JSONResponse:
        """Errors raised by the framework itself: unknown route, wrong method, unreadable body."""
        if exc.status_code == HTTPStatus.BAD_REQUEST:
            violation = FieldViolation("body", exc.detail)
            return await on_app_error(request, InvalidArgumentError([violation]))
        code = (
            ErrorCode.NOT_FOUND
            if exc.status_code == HTTPStatus.NOT_FOUND
            else ErrorCode.FAILED_PRECONDITION
            if exc.status_code < HTTPStatus.INTERNAL_SERVER_ERROR
            else ErrorCode.INTERNAL
        )
        return _render(exc.status_code, code, exc.detail, (), exc.headers)

    @app.exception_handler(Exception)
    async def on_unexpected_error(request: Request, exc: Exception) -> JSONResponse:
        # The details go to the log only; they could contain document text or internals.
        logger.error("unhandled error on %s %s", request.method, request.url.path, exc_info=exc)
        return await on_app_error(request, AppError("internal error"))


def _render(
    http_status: int,
    code: ErrorCode,
    message: str,
    violations: Sequence[FieldViolation],
    headers: Mapping[str, str] | None,
) -> JSONResponse:
    body = ErrorResponse(
        error=ErrorBody(
            code=http_status,
            status=code,
            message=message,
            field_violations=[
                FieldViolationBody(field=v.field, description=v.description) for v in violations
            ],
        )
    )
    return JSONResponse(body.model_dump(mode="json"), status_code=http_status, headers=headers)


def _field_path(location: Sequence[str | int]) -> str:
    """("body", "tags", 0) -> "tags[0]". Errors about the whole body give "body"."""
    source, *rest = location
    # For malformed JSON the only other element is a character offset, not a field.
    if not rest or isinstance(rest[0], int):
        return str(source)
    path = ""
    for part in rest:
        path += f"[{part}]" if isinstance(part, int) else f".{part}"
    return path.removeprefix(".")
