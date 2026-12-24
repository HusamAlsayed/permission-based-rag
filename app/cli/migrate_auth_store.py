"""Apply auth-store SQL migrations to Postgres."""

import os
from pathlib import Path

import psycopg

MIGRATIONS_DIR = Path(__file__).resolve().parents[2] / "migrations" / "auth"


def main() -> None:
    password = os.environ.get("AUTH_DB_PASSWORD", "")
    if not password:
        raise RuntimeError("AUTH_DB_PASSWORD must be set")

    host = os.environ.get("AUTH_DB_HOST", "127.0.0.1")
    port = int(os.environ.get("AUTH_DB_PORT", "5432"))
    database = os.environ.get("AUTH_DB_NAME", "rag_auth")
    user = os.environ.get("AUTH_DB_USER", "rag_auth")

    with psycopg.connect(
        host=host, port=port, dbname=database, user=user, password=password, autocommit=False
    ) as connection:
        for path in sorted(MIGRATIONS_DIR.glob("*.sql")):
            sql = path.read_text(encoding="utf-8")
            with connection.cursor() as cursor:
                cursor.execute(sql)
        connection.commit()


if __name__ == "__main__":
    main()
