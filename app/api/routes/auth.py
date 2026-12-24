from fastapi import APIRouter

from app.api.deps import PrincipalDep, ServicesDep
from app.api.schemas.auth import (
    InviteRequest,
    InviteResponse,
    LoginRequest,
    LoginResponse,
    ProfileResponse,
    ResetPasswordRequest,
    ResetPasswordResponse,
    UpdateProfileRequest,
)
from app.domain.access import RoleName

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/invitations")
def invite_user(
    body: InviteRequest,
    principal: PrincipalDep,
    services: ServicesDep,
) -> InviteResponse:
    invited = services.auth.invite(
        principal,
        email=body.email,
        full_name=body.full_name,
        position=RoleName(body.position),
    )
    return InviteResponse(
        email=invited.email,
        position=str(invited.position),
        invitation_token=invited.invitation_token,
        expires_at=invited.expires_at,
    )


@router.post("/reset-password")
def reset_password(body: ResetPasswordRequest, services: ServicesDep) -> ResetPasswordResponse:
    services.auth.reset_password(body.invitation_token, body.password)
    return ResetPasswordResponse(status="password_set")


@router.post("/login")
def login(body: LoginRequest, services: ServicesDep) -> LoginResponse:
    logged_in = services.auth.login(email=body.email, password=body.password)
    return LoginResponse(
        access_token=logged_in.access_token,
        token_type=logged_in.token_type,
        expires_at=logged_in.expires_at,
        roles=[str(role) for role in logged_in.roles],
    )


@router.get("/profile")
def get_profile(principal: PrincipalDep, services: ServicesDep) -> ProfileResponse:
    return ProfileResponse.from_domain(services.auth.get_profile(principal))


@router.put("/profile")
def update_profile(
    body: UpdateProfileRequest, principal: PrincipalDep, services: ServicesDep
) -> ProfileResponse:
    """Change the caller's own name and, optionally, password."""
    account = services.auth.update_profile(
        principal,
        full_name=body.full_name,
        current_password=body.current_password,
        new_password=body.new_password,
    )
    return ProfileResponse.from_domain(account)
