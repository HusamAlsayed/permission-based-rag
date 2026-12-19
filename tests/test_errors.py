from datetime import timedelta

import pytest
from fastapi.testclient import TestClient
from pydantic import JsonValue

from app.adapters.jwt_authenticator import JWTAuthenticator
from app.domain.access import Principal, RoleName, UserId
from app.domain.documents import Vector
from tests.conftest import FakeEmbedder, Login

VALID: dict[str, JsonValue] = {
    "title": "T",
    "category": "c",
    "content": "text",
    "allowed_roles": ["team-0"],
}


@pytest.mark.parametrize(
    ("change", "field", "description"),
    [
        ({"title": 5}, "title", "Input should be a valid string"),
        ({"title": "   "}, "title", "String should have at least 1 character"),
        ({"tags": ["ok", 7]}, "tags[1]", "Input should be a valid string"),
        ({"surprise": 1}, "surprise", "Extra inputs are not permitted"),
        ({"allowed_roles": []}, "allowed_roles", "List should have at least 1 item"),
        ({"allowed_roles": ["ghost"]}, "allowed_roles", "unknown role 'ghost'"),
        ({"doc_id": "../etc"}, "doc_id", "String should match pattern"),
    ],
)
def test_mismatched_body_is_reported_per_field(
    client: TestClient, login: Login, change: dict[str, JsonValue], field: str, description: str
) -> None:
    response = client.post("/v1/documents", json=VALID | change, headers=login("team-0"))

    assert response.status_code == 400
    error = response.json()["error"]
    assert (error["code"], error["status"]) == (400, "INVALID_ARGUMENT")
    assert [v["field"] for v in error["field_violations"]] == [field]
    assert error["field_violations"][0]["description"].startswith(description)


def test_all_violations_are_returned_together(client: TestClient, login: Login) -> None:
    response = client.post("/v1/documents", json={"title": 1}, headers=login("team-0"))

    fields = {v["field"] for v in response.json()["error"]["field_violations"]}
    assert fields == {"title", "category", "content", "allowed_roles"}


@pytest.mark.parametrize("body", [b"{not json", b"", b"[]", b'"text"', b"\xff\xfe"])
def test_undecodable_body_is_a_violation_of_body(
    client: TestClient, login: Login, body: bytes
) -> None:
    headers = login("team-0") | {"Content-Type": "application/json"}
    response = client.post("/v1/search", content=body, headers=headers)

    assert response.status_code == 400
    assert [v["field"] for v in response.json()["error"]["field_violations"]] == ["body"]


def test_configured_search_limit_is_enforced(client: TestClient, login: Login) -> None:
    response = client.post("/v1/search", json={"query": "q", "limit": 999}, headers=login("team-0"))

    assert response.status_code == 400
    assert response.json()["error"]["field_violations"] == [
        {"field": "limit", "description": "must be at most 20"}
    ]


def test_framework_errors_use_the_same_shape(client: TestClient) -> None:
    missing = client.get("/nope")
    wrong_method = client.get("/v1/search")

    assert missing.status_code == 404
    assert missing.json()["error"]["status"] == "NOT_FOUND"
    assert wrong_method.status_code == 405
    assert wrong_method.json()["error"]["code"] == 405


def test_unexpected_errors_hide_details(
    client: TestClient, login: Login, monkeypatch: pytest.MonkeyPatch
) -> None:
    def explode(self: FakeEmbedder, text: str) -> Vector:
        raise RuntimeError("secret detail")

    monkeypatch.setattr(FakeEmbedder, "embed_query", explode)
    response = client.post("/v1/search", json={"query": "q"}, headers=login("team-0"))

    assert response.status_code == 500
    assert response.json()["error"]["status"] == "INTERNAL"
    assert "secret detail" not in response.text


def test_requests_without_a_valid_token_are_rejected(
    client: TestClient, authenticator: JWTAuthenticator
) -> None:
    principal = Principal(UserId("someone"), frozenset({RoleName("admin")}))
    expired = authenticator.issue(principal, timedelta(minutes=-5))
    forged = JWTAuthenticator(authenticator._config, "x" * 48).issue(
        principal, timedelta(minutes=5)
    )

    for headers in ({}, *({"Authorization": f"Bearer {t}"} for t in (expired, forged, "junk"))):
        response = client.post("/v1/search", json={"query": "q"}, headers=headers)
        assert response.status_code == 401
        assert response.json()["error"]["status"] == "UNAUTHENTICATED"
