from datetime import datetime
from typing import Annotated

from pydantic import Field, StringConstraints

from app.api.schemas.base import RequestModel, ResponseModel
from app.domain.identity import UserAccount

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
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=200),
    Field(examples=["Alex Johnson"]),
]
type Password = Annotated[
    str,
    StringConstraints(min_length=8, max_length=128),
    Field(examples=["Str0ngPass!234"]),
]
type Position = Annotated[
    str,
    StringConstraints(strip_whitespace=True, to_lower=True, min_length=1, max_length=64),
    Field(examples=["senior_backend_engineer"]),
]


class InviteRequest(RequestModel):
    email: Email
    full_name: FullName
    position: Position


class InviteResponse(ResponseModel):
    email: str = Field(examples=["engineer@example.com"])
    position: str = Field(examples=["senior_backend_engineer"])
    invitation_token: str = Field(
        description="Temporary token used to set/reset password.",
        examples=["inv_01HZXWQ36NSGH7SSEMD3QY6P4D"],
    )
    expires_at: datetime = Field(examples=["2026-12-31T12:00:00Z"])


class ResetPasswordRequest(RequestModel):
    invitation_token: str = Field(
        min_length=16,
        max_length=512,
        examples=["inv_01HZXWQ36NSGH7SSEMD3QY6P4D"],
    )
    password: Password


class ResetPasswordResponse(ResponseModel):
    status: str = Field(examples=["password_reset"])


class LoginRequest(RequestModel):
    email: Email
    password: Password


class LoginResponse(ResponseModel):
    access_token: str = Field(
        examples=[
            "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9."
            "eyJzdWIiOiJhbGljZSIsInJvbGVzIjpbImVuZ2luZWVyaW5nIl19."
            "signature"
        ]
    )
    token_type: str = Field(examples=["Bearer"])
    expires_at: datetime = Field(examples=["2026-12-25T18:00:00Z"])
    roles: list[str] = Field(examples=[["engineering", "support"]])


class ProfileResponse(ResponseModel):
    email: str = Field(examples=["engineer@example.com"])
    full_name: str = Field(examples=["Alex Johnson"])
    roles: list[str] = Field(examples=[["engineering", "support"]])

    @classmethod
    def from_domain(cls, account: UserAccount) -> ProfileResponse:
        return cls(
            email=account.email,
            full_name=account.full_name,
            roles=[str(role) for role in sorted(account.roles)],
        )
