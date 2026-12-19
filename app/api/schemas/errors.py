from app.api.schemas.base import ResponseModel
from app.errors import ErrorCode


class FieldViolationBody(ResponseModel):
    field: str
    description: str


class ErrorBody(ResponseModel):
    code: int
    status: ErrorCode
    message: str
    field_violations: list[FieldViolationBody]


class ErrorResponse(ResponseModel):
    """The body of every non-2xx response."""

    error: ErrorBody
