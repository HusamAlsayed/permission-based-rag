from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from pydantic import JsonValue
from qdrant_client import QdrantClient, models

from app.adapters.jwt_authenticator import JWTAuthenticator
from app.adapters.qdrant_store import QdrantChunkStore
from app.domain.access import Principal, RoleName, UserId, Visibility
from app.domain.documents import DocumentFilter, DocumentId
from tests.conftest import DIMENSION, Headers, Login

type Params = dict[str, str | int | list[str]]


def as_user(authenticator: JWTAuthenticator, user: str, *roles: str) -> Headers:
    principal = Principal(UserId(user), frozenset(RoleName(r) for r in roles))
    return {"Authorization": f"Bearer {authenticator.issue(principal, timedelta(minutes=5))}"}


def put(client: TestClient, headers: Headers, doc_id: str, **change: JsonValue) -> None:
    """Create the document, or update it if it exists."""
    body: dict[str, JsonValue] = {
        "title": doc_id,
        "category": "c",
        "content": "text",
        "allowed_roles": ["team-0"],
    }
    body |= change
    response = client.post("/v1/documents", json=body | {"doc_id": doc_id}, headers=headers)
    if response.status_code == 409:
        response = client.put(f"/v1/documents/{doc_id}", json=body, headers=headers)
    assert response.is_success, response.text


def listed(client: TestClient, headers: Headers, params: Params | None = None) -> list[str]:
    response = client.get("/v1/documents", params=params, headers=headers)
    assert response.status_code == 200, response.text
    return sorted(document["doc_id"] for document in response.json()["documents"])


def test_list_returns_each_permitted_document_once(client: TestClient, login: Login) -> None:
    put(client, login("admin"), "a", content="long " * 500, allowed_roles=["team-0", "reader"])
    put(client, login("admin"), "b", allowed_roles=["team-1"])

    assert listed(client, login("admin")) == ["a", "b"]
    assert listed(client, login("team-0")) == ["a"]
    assert listed(client, login("reader")) == ["a"]
    assert listed(client, login("team-1", "reader")) == ["a", "b"]
    assert listed(client, login("team-2")) == []


def test_filters_do_not_widen_what_the_caller_may_see(client: TestClient, login: Login) -> None:
    put(client, login("admin"), "secret", tags=["x"], allowed_roles=["team-1"])

    filters: list[Params] = [{"search": "secret"}, {"tags": "x"}, {"writer": "someone"}]
    for params in filters:
        assert listed(client, login("admin"), params) == ["secret"]
        assert listed(client, login("team-0"), params) == []


def test_list_filters(client: TestClient, authenticator: JWTAuthenticator) -> None:
    alice = as_user(authenticator, "alice", "team-0")
    bob = as_user(authenticator, "bob", "team-0")
    put(client, alice, "a", title="Rollout Playbook", tags=["api", "rollout"])
    put(client, bob, "b", title="Onboarding", tags=["api"])

    assert listed(client, alice, {"writer": "alice"}) == ["a"]
    assert listed(client, alice, {"tags": "API"}) == ["a", "b"]
    assert listed(client, alice, {"tags": ["api", "rollout"]}) == ["a"]
    assert listed(client, alice, {"search": " PLAY "}) == ["a"]
    assert listed(client, alice, {"search": "board", "writer": "alice"}) == []


def test_writers_are_named_and_limited_to_documents_the_caller_may_see(
    client: TestClient, authenticator: JWTAuthenticator, login: Login
) -> None:
    invitation = client.post(
        "/v1/auth/invitations",
        json={"email": "zoe@example.com", "full_name": "Zoe Zimmer", "position": "team-0"},
        headers=login("admin"),
    ).json()
    credentials = {"password": "super-secret"}
    client.post(
        "/v1/auth/reset-password",
        json=credentials | {"invitation_token": invitation["invitation_token"]},
    )
    token = client.post("/v1/auth/login", json=credentials | {"email": "zoe@example.com"}).json()[
        "access_token"
    ]
    put(client, {"Authorization": f"Bearer {token}"}, "a", content="long " * 500)
    put(client, as_user(authenticator, "bob", "team-0"), "b")
    put(client, as_user(authenticator, "eve", "team-1"), "c", allowed_roles=["team-1"])

    def writers(headers: Headers) -> list[dict[str, str | None]]:
        response = client.get("/v1/writers", headers=headers)
        assert response.status_code == 200, response.text
        found: list[dict[str, str | None]] = response.json()["writers"]
        return found

    bob, zoe = writers(login("team-0"))
    assert bob == {"user_id": "bob", "full_name": None}
    assert zoe["full_name"] == "Zoe Zimmer"
    assert listed(client, login("team-0"), {"writer": str(zoe["user_id"])}) == ["a"]
    assert [w["user_id"] for w in writers(login("team-1"))] == ["eve"]
    assert len(writers(login("admin"))) == 3
    assert writers(login("team-2")) == []
    assert client.get("/v1/writers", headers=login("unknown")).status_code == 403
    assert client.get("/v1/writers").status_code == 401


def test_date_filters_include_both_days(client: TestClient, login: Login) -> None:
    put(client, login("team-0"), "a")
    document = client.get("/v1/documents/a", headers=login("team-0")).json()["document"]
    day = datetime.fromisoformat(document["updated_at"]).astimezone(UTC).date()
    before, after = str(day - timedelta(days=1)), str(day + timedelta(days=1))

    headers = login("team-0")
    assert listed(client, headers, {"from_date": str(day), "to_date": str(day)}) == ["a"]
    assert listed(client, headers, {"from_date": after}) == []
    assert listed(client, headers, {"to_date": before}) == []
    assert listed(client, headers, {"to_date": "9999-12-31"}) == ["a"]


@pytest.mark.parametrize("params", [{}, {"search": "doc"}])
def test_pages_cover_every_document_once(client: TestClient, login: Login, params: Params) -> None:
    expected = [f"doc-{n}" for n in range(6)]
    for doc_id in expected:
        put(client, login("team-0"), doc_id)
    put(client, login("admin"), "doc-hidden", allowed_roles=["team-1"])

    seen: list[str] = []
    sizes: list[int] = []
    query: Params = {**params, "limit": 2}
    while True:
        body = client.get("/v1/documents", params=query, headers=login("team-0")).json()
        seen += [document["doc_id"] for document in body["documents"]]
        sizes.append(len(body["documents"]))
        if body["next_page_token"] is None:
            break
        query["page_token"] = body["next_page_token"]

    assert sizes == [2, 2, 2]
    assert sorted(seen) == expected


def test_title_search_continues_past_one_batch(
    client: TestClient, login: Login, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("app.adapters.qdrant_store._TITLE_SCAN_BATCH", 2)
    for n in range(7):
        put(client, login("team-0"), f"doc-{n}", title="wanted" if n % 3 == 0 else "other")

    assert listed(client, login("team-0"), {"search": "wanted"}) == ["doc-0", "doc-3", "doc-6"]


@pytest.mark.parametrize(
    ("params", "field"),
    [
        ({"from_date": "yesterday"}, "from_date"),
        ({"from_date": "2026-02-01", "to_date": "2026-01-01"}, "from_date"),
        ({"limit": 0}, "limit"),
        ({"limit": 101}, "limit"),
        ({"page_token": "junk"}, "page_token"),
        ({"tags": ["ok", " "]}, "tags[1]"),
        ({"search": " "}, "search"),
        ({"author": "alice"}, "author"),
    ],
)
def test_invalid_query_is_reported_per_field(
    client: TestClient, login: Login, params: Params, field: str
) -> None:
    response = client.get("/v1/documents", params=params, headers=login("team-0"))

    assert response.status_code == 400
    assert [v["field"] for v in response.json()["error"]["field_violations"]] == [field]


def test_get_returns_the_original_text(client: TestClient, authenticator: JWTAuthenticator) -> None:
    alice = as_user(authenticator, "alice", "team-0")
    content = "\n\n".join(f"Paragraph {n}.   Two  sentences." for n in range(100))
    put(client, alice, "a", title="T", tags=["x"], content=content)

    response = client.get("/v1/documents/a", headers=alice)

    assert response.status_code == 200
    body = response.json()
    assert body["content"] == content
    assert body["document"].pop("updated_at")
    assert body["document"] == {
        "doc_id": "a",
        "title": "T",
        "category": "c",
        "tags": ["x"],
        "allowed_roles": ["team-0"],
        "writer": "alice",
    }


def test_get_does_not_reveal_that_a_hidden_document_exists(
    client: TestClient, login: Login
) -> None:
    put(client, login("admin"), "hidden", allowed_roles=["team-1"])

    hidden = client.get("/v1/documents/hidden", headers=login("team-0"))
    missing = client.get("/v1/documents/missing", headers=login("team-0"))

    assert (hidden.status_code, missing.status_code) == (404, 404)
    assert hidden.text.replace("hidden", "missing") == missing.text


@pytest.mark.parametrize("path", ["/v1/documents", "/v1/documents/a"])
def test_reading_documents_needs_a_token_and_a_known_role(
    client: TestClient, login: Login, path: str
) -> None:
    assert client.get(path).status_code == 401
    assert client.get(path, headers=login("no-such-role")).status_code == 403


def test_update_keeps_the_writer_and_replaces_the_text(
    client: TestClient, authenticator: JWTAuthenticator
) -> None:
    alice = as_user(authenticator, "alice", "team-0")
    put(client, alice, "a", content="old")
    put(client, as_user(authenticator, "root", "admin"), "a", content="new")

    body = client.get("/v1/documents/a", headers=alice).json()
    assert (body["document"]["writer"], body["content"]) == ("alice", "new")


def test_documents_indexed_before_writers_were_recorded_are_still_readable() -> None:
    client = QdrantClient(":memory:")
    store = QdrantChunkStore(client, "documents", DIMENSION, create_indexes=False)
    payload = {
        "doc_id": "old",
        "chunk_index": 0,
        "title": "Old",
        "category": "c",
        "text": "text",
        "tags": [],
        "allowed_roles": ["team-0"],
        "updated_at": "2026-01-01T00:00:00Z",
    }
    point = models.PointStruct(
        id="1b4e28ba-2fa1-5bd2-883f-0016d3cca427", vector=[1.0] * DIMENSION, payload=payload
    )
    client.upsert("documents", points=[point])

    stored = store.get_document(DocumentId("old"), Visibility.everything())
    page = store.list_documents(Visibility.everything(), DocumentFilter(), 10, None)

    assert stored is not None
    assert (stored.info.writer, stored.content) == (None, None)
    assert page.documents == (stored.info,)


def test_updating_an_older_document_stores_its_text(
    client: TestClient, login: Login, qdrant: QdrantClient
) -> None:
    put(client, login("team-0"), "a", content="old")
    qdrant.delete_payload("documents", keys=["writer", "content"], points=models.Filter())

    put(client, login("team-0"), "a", content="new")

    body = client.get("/v1/documents/a", headers=login("team-0")).json()
    assert (body["document"]["writer"], body["content"]) == (None, "new")
    assert client.delete("/v1/documents/a", headers=login("team-0")).status_code == 204


@pytest.mark.parametrize("method", ["PUT", "DELETE"])
def test_a_document_without_its_first_chunk_can_be_repaired_or_deleted(
    client: TestClient, login: Login, qdrant: QdrantClient, method: str
) -> None:
    headers = login("team-0")
    put(client, headers, "a", content="long " * 500)
    first = models.FieldCondition(key="chunk_index", match=models.MatchValue(value=0))
    qdrant.delete("documents", points_selector=models.Filter(must=[first]))
    assert client.get("/v1/documents/a", headers=headers).status_code == 404

    body = {"title": "a", "category": "c", "content": "new", "allowed_roles": ["team-0"]}
    response = client.request(
        method, "/v1/documents/a", json=body if method == "PUT" else None, headers=headers
    )

    assert response.is_success
    assert qdrant.count("documents").count == (1 if method == "PUT" else 0)


def test_indexes_are_added_to_an_existing_collection(
    qdrant: QdrantClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    QdrantChunkStore(qdrant, "documents", DIMENSION, create_indexes=False)
    created: set[str] = set()

    def record(
        collection: str, field: str, schema: models.PayloadSchemaType, *, wait: bool
    ) -> None:
        created.add(field)

    monkeypatch.setattr(qdrant, "create_payload_index", record)
    QdrantChunkStore(qdrant, "documents", DIMENSION, create_indexes=True)

    assert {"writer", "tags", "chunk_index", "updated_at"} <= created
