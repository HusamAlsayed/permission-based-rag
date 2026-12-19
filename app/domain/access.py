"""Who may do what. This is the only place permission decisions are made."""

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from enum import StrEnum
from typing import NewType

from app.errors import PermissionDeniedError

UserId = NewType("UserId", str)
RoleName = NewType("RoleName", str)


class Action(StrEnum):
    READ_DOCUMENTS = "documents.read"
    WRITE_DOCUMENTS = "documents.write"


@dataclass(frozen=True, slots=True)
class Principal:
    """The authenticated caller."""

    user_id: UserId
    roles: frozenset[RoleName]


@dataclass(frozen=True, slots=True)
class RolePolicy:
    actions: frozenset[Action]
    all_documents: bool


@dataclass(frozen=True, slots=True)
class Visibility:
    """The set of documents an operation may touch.

    Every read on ChunkStore requires one, so a query without a permission filter
    does not type-check.
    """

    roles: frozenset[RoleName]
    unrestricted: bool = False

    def __post_init__(self) -> None:
        if not self.roles and not self.unrestricted:
            raise ValueError("a restricted visibility needs at least one role")

    @classmethod
    def everything(cls) -> Visibility:
        return cls(roles=frozenset(), unrestricted=True)


class AccessPolicy:
    def __init__(self, roles: Mapping[RoleName, RolePolicy]) -> None:
        self._roles = dict(roles)

    def authorize(self, principal: Principal, action: Action) -> Visibility:
        """Return the documents `principal` may perform `action` on, or raise.

        Only roles that grant this action count. Being able to read a document through
        one role and to write through another does not add up to writing that document.
        """
        granting = {
            name: policy
            for name in principal.roles
            if (policy := self._roles.get(name)) is not None and action in policy.actions
        }
        if not granting:
            raise PermissionDeniedError(f"none of your roles grant {action.value}")
        if any(policy.all_documents for policy in granting.values()):
            return Visibility.everything()
        return Visibility(roles=frozenset(granting))

    def is_known(self, role: RoleName) -> bool:
        return role in self._roles

    def known_roles(self) -> Iterable[RoleName]:
        return sorted(self._roles)
