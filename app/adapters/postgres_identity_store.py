import json
from collections.abc import Collection

import psycopg

from app.domain.access import RoleName, UserId
from app.domain.identity import Invitation, UserAccount
from app.telemetry import span


class PostgresIdentityStore:
    def __init__(
        self,
        *,
        host: str,
        port: int,
        database: str,
        user: str,
        password: str,
    ) -> None:
        self._connection = psycopg.connect(
            host=host,
            port=port,
            dbname=database,
            user=user,
            password=password,
            autocommit=False,
        )

    @span("postgres.save_invitation")
    def save_invitation(self, invitation: Invitation) -> None:
        with self._connection.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO auth_invitations (token, email, full_name, roles_json, expires_at)
                VALUES (%s, %s, %s, %s, %s)
                ON CONFLICT(token) DO UPDATE SET
                    email = excluded.email,
                    full_name = excluded.full_name,
                    roles_json = excluded.roles_json,
                    expires_at = excluded.expires_at
                """,
                (
                    invitation.token,
                    invitation.email,
                    invitation.full_name,
                    json.dumps([str(role) for role in sorted(invitation.roles)]),
                    invitation.expires_at,
                ),
            )
        self._connection.commit()

    @span("postgres.consume_invitation")
    def consume_invitation(self, token: str) -> Invitation | None:
        with self._connection.cursor() as cursor:
            cursor.execute(
                """
                DELETE FROM auth_invitations
                WHERE token = %s
                RETURNING token, email, full_name, roles_json, expires_at
                """,
                (token,),
            )
            row = cursor.fetchone()
        self._connection.commit()
        if row is None:
            return None
        token_value, email, full_name, roles_json, expires_at = row
        return Invitation(
            token=token_value,
            email=email,
            full_name=full_name,
            roles=frozenset(RoleName(role) for role in json.loads(roles_json)),
            expires_at=expires_at,
        )

    @span("postgres.save_user")
    def save_user(self, account: UserAccount) -> None:
        with self._connection.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO auth_users (email, user_id, full_name, roles_json, password_hash)
                VALUES (%s, %s, %s, %s, %s)
                ON CONFLICT(email) DO UPDATE SET
                    user_id = excluded.user_id,
                    full_name = excluded.full_name,
                    roles_json = excluded.roles_json,
                    password_hash = excluded.password_hash
                """,
                (
                    account.email,
                    account.user_id,
                    account.full_name,
                    json.dumps([str(role) for role in sorted(account.roles)]),
                    account.password_hash,
                ),
            )
        self._connection.commit()

    @span("postgres.get_user_by_email")
    def get_user_by_email(self, email: str) -> UserAccount | None:
        with self._connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT email, user_id, full_name, roles_json, password_hash
                FROM auth_users
                WHERE email = %s
                """,
                (email,),
            )
            row = cursor.fetchone()
        return None if row is None else _to_account(row)

    @span("postgres.get_full_names")
    def get_full_names(self, user_ids: Collection[UserId]) -> dict[UserId, str]:
        with self._connection.cursor() as cursor:
            cursor.execute(
                "SELECT user_id, full_name FROM auth_users WHERE user_id = ANY(%s)",
                (list(user_ids),),
            )
            rows = cursor.fetchall()
        self._connection.commit()
        return {UserId(user_id): full_name for user_id, full_name in rows}

    def get_user(self, user_id: UserId) -> UserAccount | None:
        with self._connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT email, user_id, full_name, roles_json, password_hash
                FROM auth_users
                WHERE user_id = %s
                """,
                (user_id,),
            )
            row = cursor.fetchone()
        self._connection.commit()
        return None if row is None else _to_account(row)

    def update_profile(
        self, user_id: UserId, *, full_name: str, password_hash: str | None
    ) -> UserAccount | None:
        with self._connection.cursor() as cursor:
            cursor.execute(
                """
                UPDATE auth_users
                SET full_name = %s, password_hash = COALESCE(%s, password_hash)
                WHERE user_id = %s
                RETURNING email, user_id, full_name, roles_json, password_hash
                """,
                (full_name, password_hash, user_id),
            )
            row = cursor.fetchone()
        self._connection.commit()
        return None if row is None else _to_account(row)


def _to_account(row: tuple[str, str, str, str, str]) -> UserAccount:
    email, user_id, full_name, roles_json, password_hash = row
    return UserAccount(
        user_id=UserId(user_id),
        email=email,
        full_name=full_name,
        roles=frozenset(RoleName(role) for role in json.loads(roles_json)),
        password_hash=password_hash,
    )
