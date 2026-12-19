from datetime import UTC, datetime, timedelta

import jwt
from pydantic import BaseModel, ValidationError

from app.config import AuthConfig
from app.domain.access import Principal, RoleName, UserId
from app.errors import UnauthenticatedError

ALGORITHM = "HS256"


class TokenClaims(BaseModel):
    """The claims we rely on. Others are allowed and ignored."""

    sub: str
    roles: list[str]


class JWTAuthenticator:
    def __init__(self, config: AuthConfig, secret: str) -> None:
        self._config = config
        self._secret = secret

    def authenticate(self, token: str) -> Principal:
        try:
            payload = jwt.decode(
                token,
                self._secret,
                algorithms=[ALGORITHM],
                issuer=self._config.issuer,
                audience=self._config.audience,
                options={"require": ["exp", "iss", "aud", "sub"]},
            )
            claims = TokenClaims.model_validate(payload)
        except (jwt.InvalidTokenError, ValidationError) as exc:
            raise UnauthenticatedError("invalid or expired access token") from exc
        return Principal(
            user_id=UserId(claims.sub),
            roles=frozenset(RoleName(role) for role in claims.roles),
        )

    def issue(self, principal: Principal, lifetime: timedelta) -> str:
        """Create a token. For local use and tests; production tokens come from your IdP."""
        return jwt.encode(
            {
                "sub": principal.user_id,
                "roles": sorted(principal.roles),
                "iss": self._config.issuer,
                "aud": self._config.audience,
                "exp": datetime.now(UTC) + lifetime,
            },
            self._secret,
            algorithm=ALGORITHM,
        )
