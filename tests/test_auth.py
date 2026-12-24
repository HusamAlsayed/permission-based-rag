from typing import cast

import pytest
from fastapi.testclient import TestClient

from tests.conftest import Headers, Login


def _invite(client: TestClient, headers: Headers, *, position: str = "team-0") -> dict[str, object]:
    response = client.post(
        "/v1/auth/invitations",
        json={"email": "new.user@example.com", "full_name": "New User", "position": position},
        headers=headers,
    )
    assert response.status_code == 200
    return cast(dict[str, object], response.json())


def test_admin_can_invite_then_reset_password_then_login(client: TestClient, login: Login) -> None:
    invited = _invite(client, login("admin"))

    reset = client.post(
        "/v1/auth/reset-password",
        json={"invitation_token": invited["invitation_token"], "password": "super-secret"},
    )
    assert reset.status_code == 200
    assert reset.json() == {"status": "password_set"}

    logged_in = client.post(
        "/v1/auth/login",
        json={"email": "new.user@example.com", "password": "super-secret"},
    )
    assert logged_in.status_code == 200
    body = logged_in.json()
    assert body["token_type"] == "Bearer"
    assert body["roles"] == ["team-0"]
    assert isinstance(body["access_token"], str)


def test_only_admin_can_invite(client: TestClient, login: Login) -> None:
    response = client.post(
        "/v1/auth/invitations",
        json={"email": "new.user@example.com", "full_name": "New User", "position": "team-0"},
        headers=login("team-0"),
    )
    assert response.status_code == 403
    assert response.json()["error"]["status"] == "PERMISSION_DENIED"


def test_invite_rejects_unknown_role(client: TestClient, login: Login) -> None:
    response = client.post(
        "/v1/auth/invitations",
        json={"email": "new.user@example.com", "full_name": "New User", "position": "sales"},
        headers=login("admin"),
    )
    assert response.status_code == 400
    violation = response.json()["error"]["field_violations"][0]
    assert violation["field"] == "position"
    assert "unknown role" in violation["description"]


def test_invite_rejects_invalid_email(client: TestClient, login: Login) -> None:
    response = client.post(
        "/v1/auth/invitations",
        json={"email": "not-an-email", "full_name": "New User", "position": "team-0"},
        headers=login("admin"),
    )
    assert response.status_code == 400
    violation = response.json()["error"]["field_violations"][0]
    assert violation["field"] == "email"


def test_reset_password_rejects_invalid_invitation_token(client: TestClient) -> None:
    response = client.post(
        "/v1/auth/reset-password",
        json={"invitation_token": "x" * 24, "password": "super-secret"},
    )
    assert response.status_code == 401
    assert response.json()["error"]["status"] == "UNAUTHENTICATED"


def test_login_rejects_invalid_credentials(client: TestClient, login: Login) -> None:
    _invite(client, login("admin"))

    response = client.post(
        "/v1/auth/login",
        json={"email": "new.user@example.com", "password": "wrong-secret"},
    )
    assert response.status_code == 401
    assert response.json()["error"]["status"] == "UNAUTHENTICATED"


EMAIL = "new.user@example.com"
PASSWORD = "super-secret"


def _sign_in(client: TestClient, password: str = PASSWORD) -> Headers:
    response = client.post("/v1/auth/login", json={"email": EMAIL, "password": password})
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


@pytest.fixture
def user(client: TestClient, login: Login) -> Headers:
    """A signed-in user with an account, unlike those of `login`."""
    token = _invite(client, login("admin"))["invitation_token"]
    body = {"invitation_token": token, "password": PASSWORD}
    assert client.post("/v1/auth/reset-password", json=body).status_code == 200
    return _sign_in(client)


def _profile(client: TestClient, headers: Headers) -> dict[str, object]:
    response = client.get("/v1/auth/profile", headers=headers)
    assert response.status_code == 200
    return cast(dict[str, object], response.json())


def test_update_profile_changes_the_name_and_keeps_the_password(
    client: TestClient, user: Headers
) -> None:
    assert _profile(client, user) == {"email": EMAIL, "full_name": "New User", "roles": ["team-0"]}

    response = client.put("/v1/auth/profile", json={"full_name": "  Sam Lee "}, headers=user)

    assert response.status_code == 200
    assert response.json() == {"email": EMAIL, "full_name": "Sam Lee", "roles": ["team-0"]}
    assert _profile(client, _sign_in(client)) == response.json()


def test_update_profile_changes_the_password(client: TestClient, user: Headers) -> None:
    body = {"full_name": "Sam", "current_password": PASSWORD, "new_password": "even-more-secret"}
    response = client.put("/v1/auth/profile", json=body, headers=user)

    assert response.status_code == 200
    assert "password" not in response.text
    _sign_in(client, "even-more-secret")
    old = client.post("/v1/auth/login", json={"email": EMAIL, "password": PASSWORD})
    assert old.status_code == 401


@pytest.mark.parametrize(
    ("changes", "field"),
    [
        ({"full_name": "   "}, "full_name"),
        ({"full_name": "x" * 201}, "full_name"),
        ({"full_name": "Sam\x00Lee"}, "full_name"),
        ({"email": "other@example.com"}, "email"),
        ({"new_password": "even-more-secret"}, "current_password"),
        ({"current_password": PASSWORD}, "new_password"),
        ({"current_password": PASSWORD, "new_password": "short"}, "new_password"),
        ({"current_password": "wrong-secret", "new_password": "x" * 12}, "current_password"),
    ],
)
def test_update_profile_rejects_invalid_input_and_changes_nothing(
    client: TestClient, user: Headers, changes: dict[str, str], field: str
) -> None:
    response = client.put("/v1/auth/profile", json={"full_name": "Sam"} | changes, headers=user)

    assert response.status_code == 400
    assert [v["field"] for v in response.json()["error"]["field_violations"]] == [field]
    assert _profile(client, _sign_in(client))["full_name"] == "New User"


def test_profile_needs_a_token_with_an_account(client: TestClient, login: Login) -> None:
    body = {"full_name": "Sam"}
    assert client.get("/v1/auth/profile").status_code == 401
    assert client.put("/v1/auth/profile", json=body).status_code == 401
    assert client.get("/v1/auth/profile", headers=login("admin")).status_code == 404
    assert client.put("/v1/auth/profile", json=body, headers=login("admin")).status_code == 404
