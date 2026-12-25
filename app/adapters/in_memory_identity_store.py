from collections.abc import Collection
from dataclasses import replace

from app.domain.access import UserId
from app.domain.identity import Invitation, UserAccount


class InMemoryIdentityStore:
    def __init__(self) -> None:
        self._invitations: dict[str, Invitation] = {}
        self._users_by_email: dict[str, UserAccount] = {}

    def save_invitation(self, invitation: Invitation) -> None:
        self._invitations[invitation.token] = invitation

    def consume_invitation(self, token: str) -> Invitation | None:
        return self._invitations.pop(token, None)

    def save_user(self, account: UserAccount) -> None:
        self._users_by_email[account.email] = account

    def get_user_by_email(self, email: str) -> UserAccount | None:
        return self._users_by_email.get(email)

    def get_full_names(self, user_ids: Collection[UserId]) -> dict[UserId, str]:
        accounts = self._users_by_email.values()
        return {a.user_id: a.full_name for a in accounts if a.user_id in user_ids}

    def get_user(self, user_id: UserId) -> UserAccount | None:
        accounts = self._users_by_email.values()
        return next((account for account in accounts if account.user_id == user_id), None)

    def update_profile(
        self, user_id: UserId, *, full_name: str, password_hash: str | None
    ) -> UserAccount | None:
        account = self.get_user(user_id)
        if account is None:
            return None
        updated = replace(
            account,
            full_name=full_name,
            password_hash=account.password_hash if password_hash is None else password_hash,
        )
        self._users_by_email[account.email] = updated
        return updated
