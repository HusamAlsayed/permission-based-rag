"""Print a one-day access token for local testing."""

import argparse
from datetime import timedelta

from app.adapters.jwt_authenticator import JWTAuthenticator
from app.config import load_config, load_secrets
from app.domain.access import Principal, RoleName, UserId


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--user", required=True)
    parser.add_argument("--roles", required=True, help="comma-separated, e.g. engineering,support")
    args = parser.parse_args()
    user: str = args.user
    roles: str = args.roles

    principal = Principal(
        user_id=UserId(user),
        roles=frozenset(RoleName(role.strip()) for role in roles.split(",") if role.strip()),
    )
    authenticator = JWTAuthenticator(load_config().auth, load_secrets().jwt_secret)
    print(authenticator.issue(principal, timedelta(days=1)))


if __name__ == "__main__":
    main()
