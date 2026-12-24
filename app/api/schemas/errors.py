from pydantic import Field

from app.api.schemas.base import ResponseModel
from app.errors import ErrorCode


class FieldViolationBody(ResponseModel):
    field: str = Field(examples=["tags[1]"])
    description: str = Field(examples=["Input should be a valid string"])


class ErrorBody(ResponseModel):
    code: int = Field(examples=[400])
    status: ErrorCode = Field(examples=["INVALID_ARGUMENT"])
    message: str = Field(examples=["request validation failed"])
    field_violations: list[FieldViolationBody] = Field(
        examples=[[{"field": "tags[1]", "description": "Input should be a valid string"}]]
    )


class ErrorResponse(ResponseModel):
    """The body of every non-2xx response."""

    error: ErrorBody = Field(
        examples=[
            {
                "code": 400,
                "status": "INVALID_ARGUMENT",
                "message": "request validation failed",
                "field_violations": [
                    {"field": "tags[1]", "description": "Input should be a valid string"}
                ],
            }
        ]
    )
