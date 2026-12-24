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
