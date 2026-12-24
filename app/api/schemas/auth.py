from datetime import datetime
from typing import Annotated

from pydantic import Field, StringConstraints

from app.api.schemas.base import RequestModel, ResponseModel

type Email = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        to_lower=True,
        min_length=3,
        max_length=320,
        pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$",
    ),
    Field(examples=["engineer@example.com"]),
]
type FullName = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)
]
type Password = Annotated[str, StringConstraints(min_length=8, max_length=128)]
type Position = Annotated[
    str, StringConstraints(strip_whitespace=True, to_lower=True, min_length=1, max_length=64)
]


class InviteRequest(RequestModel):
    email: Email
    full_name: FullName
    position: Position


class InviteResponse(ResponseModel):
    email: str
    position: str
    invitation_token: str = Field(description="Temporary token used to set/reset password.")
    expires_at: datetime


class ResetPasswordRequest(RequestModel):
    invitation_token: str = Field(min_length=16, max_length=512)
    password: Password


class ResetPasswordResponse(ResponseModel):
    status: str


class LoginRequest(RequestModel):
    email: Email
    password: Password


class LoginResponse(ResponseModel):
    access_token: str
    token_type: str
    expires_at: datetime
    roles: list[str]
