import base64
import hashlib
import hmac
import logging
import secrets
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from app.domain.access import Principal, RoleName, UserId
from app.domain.identity import Invitation, UserAccount
from app.domain.ports import IdentityStore, TokenIssuer
from app.errors import (
    FieldViolation,
    InvalidArgumentError,
    NotFoundError,
    PermissionDeniedError,
    UnauthenticatedError,
)

logger = logging.getLogger(__name__)

INVITATION_TTL = timedelta(days=7)
ACCESS_TOKEN_TTL = timedelta(hours=12)
MIN_PASSWORD_LENGTH = 8
ADMIN_ROLE = RoleName("admin")


@dataclass(frozen=True, slots=True)
class InviteResult:
    email: str
    full_name: str
    position: RoleName
    invitation_token: str
    expires_at: datetime


@dataclass(frozen=True, slots=True)
class LoginResult:
    access_token: str
    token_type: str
    expires_at: datetime
    roles: tuple[RoleName, ...]


class AuthService:
    def __init__(
        self,
        store: IdentityStore,
        issuer: TokenIssuer,
        known_roles: frozenset[RoleName],
    ) -> None:
        self._store = store
        self._issuer = issuer
        self._known_roles = known_roles

    def invite(
        self,
        principal: Principal,
        *,
        email: str,
        full_name: str,
        position: RoleName,
    ) -> InviteResult:
        if ADMIN_ROLE not in principal.roles:
            raise PermissionDeniedError("only admins may invite users")
        self._validate_invite(full_name=full_name, position=position)
        token = secrets.token_urlsafe(32)
        expires_at = datetime.now(UTC) + INVITATION_TTL
        invitation = Invitation(
            token=token,
            email=email,
            full_name=full_name,
            roles=frozenset({position}),
            expires_at=expires_at,
        )
        self._store.save_invitation(invitation)
        return InviteResult(
            email=invitation.email,
            full_name=invitation.full_name,
            position=position,
            invitation_token=invitation.token,
            expires_at=invitation.expires_at,
        )

    def reset_password(self, invitation_token: str, password: str) -> None:
        invitation = self._store.consume_invitation(invitation_token)
        if invitation is None or invitation.expires_at < datetime.now(UTC):
            raise UnauthenticatedError("invalid or expired invitation token")
        _check_password_length("password", password)
        account = UserAccount(
            user_id=UserId(str(uuid.uuid4())),
            email=invitation.email,
            full_name=invitation.full_name,
            roles=invitation.roles,
            password_hash=_hash_password(password),
        )
        self._store.save_user(account)

    def login(self, *, email: str, password: str) -> LoginResult:
        account = self._store.get_user_by_email(email)
        if account is None or not _verify_password(password, account.password_hash):
            raise UnauthenticatedError("invalid email or password")
        logger.info("login user=%s", account.user_id)
        expires_at = datetime.now(UTC) + ACCESS_TOKEN_TTL
        token = self._issuer.issue(
            Principal(user_id=account.user_id, roles=account.roles),
            ACCESS_TOKEN_TTL,
        )
        return LoginResult(
            access_token=token,
            token_type="Bearer",
            expires_at=expires_at,
            roles=tuple(sorted(account.roles)),
        )

    def get_profile(self, principal: Principal) -> UserAccount:
        account = self._store.get_user(principal.user_id)
        if account is None:
            raise _no_account()
        return account

    def update_profile(
        self,
        principal: Principal,
        *,
        full_name: str,
        current_password: str | None = None,
        new_password: str | None = None,
    ) -> UserAccount:
        """Change the caller's own name and, if `new_password` is given, their password.

        A wrong current password is an invalid argument, not a failed authentication: the
        access token is fine, and clients end the session when it is refused.
        """
        account = self.get_profile(principal)
        if not full_name.strip():
            raise InvalidArgumentError([FieldViolation("full_name", "must not be empty")])
        password_hash: str | None = None
        if new_password is not None:
            _check_password_length("new_password", new_password)
            if current_password is None:
                raise InvalidArgumentError(
                    [FieldViolation("current_password", "is required to set a new password")]
                )
            if not _verify_password(current_password, account.password_hash):
                raise InvalidArgumentError(
                    [FieldViolation("current_password", "does not match your password")]
                )
            password_hash = _hash_password(new_password)
        elif current_password is not None:
            raise InvalidArgumentError(
                [FieldViolation("new_password", "is required with current_password")]
            )
        updated = self._store.update_profile(
            principal.user_id, full_name=full_name, password_hash=password_hash
        )
        if updated is None:
            raise _no_account()
        return updated

    def _validate_invite(self, *, full_name: str, position: RoleName) -> None:
        violations: list[FieldViolation] = []
        if not full_name.strip():
            violations.append(FieldViolation("full_name", "must not be empty"))
        if position not in self._known_roles:
            known = ", ".join(sorted(str(role) for role in self._known_roles))
            violations.append(
                FieldViolation("position", f"unknown role {position!r}; known roles: {known}")
            )
        if violations:
            raise InvalidArgumentError(violations)


def _no_account() -> NotFoundError:
    # Tokens from `make token` have none, nor do those from before a new invitation was accepted.
    return NotFoundError("there is no account for this access token; sign in again")


def _check_password_length(field: str, password: str) -> None:
    if len(password) < MIN_PASSWORD_LENGTH:
        raise InvalidArgumentError(
            [FieldViolation(field, f"must be at least {MIN_PASSWORD_LENGTH} characters")]
        )


def _hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=16384, r=8, p=1)
    encoded_salt = base64.b64encode(salt).decode("ascii")
    encoded_digest = base64.b64encode(digest).decode("ascii")
    return f"scrypt${encoded_salt}${encoded_digest}"


def _verify_password(password: str, stored_hash: str) -> bool:
    try:
        _, encoded_salt, encoded_digest = stored_hash.split("$", maxsplit=2)
    except ValueError:
        return False
    salt = base64.b64decode(encoded_salt)
    expected = base64.b64decode(encoded_digest)
    actual = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=16384, r=8, p=1)
    return hmac.compare_digest(actual, expected)
