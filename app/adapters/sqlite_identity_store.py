import json
import sqlite3
import threading
from datetime import datetime
from pathlib import Path

from app.domain.access import RoleName, UserId
from app.domain.identity import Invitation, UserAccount


class SQLiteIdentityStore:
    def __init__(self, path: str) -> None:
        db_path = Path(path)
        if db_path.parent != Path("."):
            db_path.parent.mkdir(parents=True, exist_ok=True)
        self._connection = sqlite3.connect(path, check_same_thread=False)
        self._lock = threading.Lock()
        self._init_schema()

    def save_invitation(self, invitation: Invitation) -> None:
        with self._lock, self._connection:
            self._connection.execute(
                """
                INSERT OR REPLACE INTO invitations (token, email, full_name, roles_json, expires_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    invitation.token,
                    invitation.email,
                    invitation.full_name,
                    json.dumps([str(role) for role in sorted(invitation.roles)]),
                    invitation.expires_at.isoformat(),
                ),
            )

    def consume_invitation(self, token: str) -> Invitation | None:
        with self._lock, self._connection:
            row = self._connection.execute(
                """
                SELECT token, email, full_name, roles_json, expires_at
                FROM invitations
                WHERE token = ?
                """,
                (token,),
            ).fetchone()
            if row is None:
                return None
            self._connection.execute("DELETE FROM invitations WHERE token = ?", (token,))
        return Invitation(
            token=row[0],
            email=row[1],
            full_name=row[2],
            roles=frozenset(RoleName(role) for role in json.loads(row[3])),
            expires_at=datetime.fromisoformat(row[4]),
        )

    def save_user(self, account: UserAccount) -> None:
        with self._lock, self._connection:
            self._connection.execute(
                """
                INSERT INTO users (email, user_id, full_name, roles_json, password_hash)
                VALUES (?, ?, ?, ?, ?)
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

    def get_user_by_email(self, email: str) -> UserAccount | None:
        with self._lock:
            row = self._connection.execute(
                """
                SELECT email, user_id, full_name, roles_json, password_hash
                FROM users
                WHERE email = ?
                """,
                (email,),
            ).fetchone()
        if row is None:
            return None
        return UserAccount(
            user_id=UserId(row[1]),
            email=row[0],
            full_name=row[2],
            roles=frozenset(RoleName(role) for role in json.loads(row[3])),
            password_hash=row[4],
        )

    def _init_schema(self) -> None:
        with self._lock, self._connection:
            self._connection.execute(
                """
                CREATE TABLE IF NOT EXISTS invitations (
                    token TEXT PRIMARY KEY,
                    email TEXT NOT NULL,
                    full_name TEXT NOT NULL,
                    roles_json TEXT NOT NULL,
                    expires_at TEXT NOT NULL
                )
                """
            )
            self._connection.execute(
                """
                CREATE TABLE IF NOT EXISTS users (
                    email TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    full_name TEXT NOT NULL,
                    roles_json TEXT NOT NULL,
                    password_hash TEXT NOT NULL
                )
                """
            )
