from typing import cast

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
