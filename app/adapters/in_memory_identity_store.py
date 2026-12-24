from app.domain.access import UserId
from app.domain.identity import Invitation, UserAccount


class InMemoryIdentityStore:
    def __init__(self) -> None:
        self._invitations: dict[str, Invitation] = {}
        self._users_by_email: dict[str, UserAccount] = {}
        self._photos_by_email: dict[str, bytes] = {}

    def save_invitation(self, invitation: Invitation) -> None:
        self._invitations[invitation.token] = invitation

    def consume_invitation(self, token: str) -> Invitation | None:
        return self._invitations.pop(token, None)

    def save_user(self, account: UserAccount) -> None:
        self._users_by_email[account.email] = account

    def get_user_by_email(self, email: str) -> UserAccount | None:
        return self._users_by_email.get(email)

    def get_user(self, user_id: UserId) -> UserAccount | None:
        accounts = self._users_by_email.values()
        return next((account for account in accounts if account.user_id == user_id), None)

    def get_photo(self, user_id: UserId) -> bytes | None:
        account = self.get_user(user_id)
        return None if account is None else self._photos_by_email.get(account.email)

    def set_photo(self, user_id: UserId, photo: bytes | None) -> bool:
        account = self.get_user(user_id)
        if account is None:
            return False
        if photo is None:
            self._photos_by_email.pop(account.email, None)
        else:
            self._photos_by_email[account.email] = photo
        return True
