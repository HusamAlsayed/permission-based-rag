from dataclasses import dataclass
from datetime import datetime

from app.domain.access import RoleName, UserId


@dataclass(frozen=True, slots=True)
class Invitation:
    token: str
    email: str
    full_name: str
    roles: frozenset[RoleName]
    expires_at: datetime


@dataclass(frozen=True, slots=True)
class UserAccount:
    user_id: UserId
    email: str
    full_name: str
    roles: frozenset[RoleName]
    password_hash: str
