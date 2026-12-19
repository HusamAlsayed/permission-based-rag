"""Base classes and constrained types shared by all request and response bodies."""

from typing import Annotated

from pydantic import BaseModel, ConfigDict, StringConstraints


class RequestModel(BaseModel):
    """Strict decoding: unknown fields are rejected and nothing is coerced ("5" is not 5)."""

    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)


class ResponseModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


# Surrounding whitespace is stripped before the length check, so "  " is rejected.
type Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=300)]
type Label = Annotated[
    str, StringConstraints(strip_whitespace=True, to_lower=True, min_length=1, max_length=64)
]
type Content = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500_000)
]
type QueryText = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=4_000)
]
type DocumentIdStr = Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9._-]{1,128}$")]
