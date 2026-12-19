"""Application errors, modelled on gRPC status codes.

Services and adapters raise these. They know nothing about HTTP: the api layer maps
each code to a status and renders the response body (app/api/error_handlers.py).
"""

from collections.abc import Sequence
from dataclasses import dataclass
from enum import StrEnum
from typing import ClassVar


class ErrorCode(StrEnum):
    INVALID_ARGUMENT = "INVALID_ARGUMENT"
    FAILED_PRECONDITION = "FAILED_PRECONDITION"
    UNAUTHENTICATED = "UNAUTHENTICATED"
    PERMISSION_DENIED = "PERMISSION_DENIED"
    NOT_FOUND = "NOT_FOUND"
    ALREADY_EXISTS = "ALREADY_EXISTS"
    INTERNAL = "INTERNAL"
    UNAVAILABLE = "UNAVAILABLE"


@dataclass(frozen=True, slots=True)
class FieldViolation:
    """Equivalent of errdetails.BadRequest_FieldViolation."""

    field: str
    description: str


class AppError(Exception):
    code: ClassVar[ErrorCode] = ErrorCode.INTERNAL

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class InvalidArgumentError(AppError):
    code = ErrorCode.INVALID_ARGUMENT

    def __init__(self, violations: Sequence[FieldViolation]) -> None:
        super().__init__("request validation failed")
        self.violations = tuple(violations)


class FailedPreconditionError(AppError):
    code = ErrorCode.FAILED_PRECONDITION


class UnauthenticatedError(AppError):
    code = ErrorCode.UNAUTHENTICATED


class PermissionDeniedError(AppError):
    code = ErrorCode.PERMISSION_DENIED


class NotFoundError(AppError):
    code = ErrorCode.NOT_FOUND


class AlreadyExistsError(AppError):
    code = ErrorCode.ALREADY_EXISTS


class UnavailableError(AppError):
    code = ErrorCode.UNAVAILABLE
