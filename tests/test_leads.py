"""Automated API tests for the Druve Media Mini Lead Management API."""

import os
import sys
import uuid
from collections.abc import Generator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from database import Base, get_db  # noqa: E402
from main import app  # noqa: E402


def _build_test_engine():
    """Create an isolated test engine from TEST_DATABASE_URL or in-memory SQLite."""
    test_db_url = os.getenv("TEST_DATABASE_URL")
    if test_db_url:
        return create_engine(test_db_url, pool_pre_ping=True)
    return create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )


test_engine = _build_test_engine()
TestingSessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=test_engine,
)


@pytest.fixture()
def client() -> Generator[TestClient, None, None]:
    """Provide a FastAPI TestClient backed by a clean, isolated database."""
    Base.metadata.drop_all(bind=test_engine)
    Base.metadata.create_all(bind=test_engine)

    def override_get_db() -> Generator[Session, None, None]:
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    try:
        yield TestClient(app)
    finally:
        app.dependency_overrides.clear()
        Base.metadata.drop_all(bind=test_engine)


def test_health_check(client: TestClient) -> None:
    """GET /health returns 200 and service ok status."""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_create_lead_valid(client: TestClient) -> None:
    """POST /leads creates a lead with UUID, default New status, and timestamps."""
    payload = {
        "name": "  Aarav Mehta  ",
        "phone": "  +919876543210  ",
        "email": "aarav@example.com",
        "source": "WhatsApp",
    }
    response = client.post("/leads", json=payload)
    assert response.status_code == 201
    data = response.json()

    parsed_id = uuid.UUID(data["id"])
    assert str(parsed_id) == data["id"]
    assert data["name"] == "Aarav Mehta"
    assert data["phone"] == "+919876543210"
    assert data["email"] == "aarav@example.com"
    assert data["source"] == "WhatsApp"
    assert data["status"] == "New"
    assert data["created_at"] is not None
    assert data["updated_at"] is not None


def test_create_lead_without_optional_email(client: TestClient) -> None:
    """POST /leads succeeds when optional email is omitted."""
    response = client.post(
        "/leads",
        json={
            "name": "Priya Nair",
            "phone": "+919811122233",
            "source": "Instagram",
        },
    )
    assert response.status_code == 201
    data = response.json()
    assert data["email"] is None
    assert data["status"] == "New"


@pytest.mark.parametrize(
    "payload",
    [
        {"phone": "+919811122233", "source": "Website"},
        {"name": "No Phone", "source": "Website"},
        {"name": "No Source", "phone": "+919811122233"},
    ],
)
def test_create_lead_missing_required_fields(
    client: TestClient,
    payload: dict[str, str],
) -> None:
    """POST /leads fails with 422 when required fields are omitted."""
    response = client.post("/leads", json=payload)
    assert response.status_code == 422


@pytest.mark.parametrize(
    "payload",
    [
        {"name": "   ", "phone": "+919811122233", "source": "Manual"},
        {"name": "Valid Name", "phone": "   ", "source": "Manual"},
        {"name": "A" * 151, "phone": "+919811122233", "source": "Manual"},
        {"name": "Valid Name", "phone": "1" * 21, "source": "Manual"},
    ],
)
def test_create_lead_blank_or_oversized_text(
    client: TestClient,
    payload: dict[str, str],
) -> None:
    """POST /leads rejects blank whitespace-only or oversized name/phone strings."""
    response = client.post("/leads", json=payload)
    assert response.status_code == 422


@pytest.mark.parametrize("bad_email", ["not-an-email", "", "   "])
def test_create_lead_invalid_email(client: TestClient, bad_email: str) -> None:
    """POST /leads fails with 422 on malformed or empty email strings."""
    response = client.post(
        "/leads",
        json={
            "name": "Email Tester",
            "phone": "+919811122233",
            "email": bad_email,
            "source": "Website",
        },
    )
    assert response.status_code == 422


@pytest.mark.parametrize(
    "overrides",
    [
        {"source": "Facebook"},
        {"status": "Pending"},
    ],
)
def test_create_lead_invalid_enums(
    client: TestClient,
    overrides: dict[str, str],
) -> None:
    """POST /leads rejects invalid source or status enum values with 422."""
    payload = {
        "name": "Enum Tester",
        "phone": "+919811122233",
        "source": "Manual",
        **overrides,
    }
    response = client.post("/leads", json=payload)
    assert response.status_code == 422


def test_missing_and_malformed_uuid_errors(client: TestClient) -> None:
    """GET, PATCH, and DELETE return 404 for unknown UUID and 422 for malformed UUID."""
    missing_id = str(uuid.uuid4())

    get_missing = client.get(f"/leads/{missing_id}")
    assert get_missing.status_code == 404
    assert get_missing.json() == {"detail": "Lead not found"}

    patch_missing = client.patch(f"/leads/{missing_id}", json={"status": "Contacted"})
    assert patch_missing.status_code == 404

    delete_missing = client.delete(f"/leads/{missing_id}")
    assert delete_missing.status_code == 404

    assert client.get("/leads/not-a-uuid").status_code == 422
    assert client.patch("/leads/not-a-uuid", json={"name": "X"}).status_code == 422
    assert client.delete("/leads/not-a-uuid").status_code == 422


def test_patch_lead_partial_update_and_null_rules(client: TestClient) -> None:
    """PATCH updates provided fields, allows email=null, and rejects non-null field nulls."""
    created = client.post(
        "/leads",
        json={
            "name": "Rohan Kulkarni",
            "phone": "+919822233344",
            "email": "rohan@example.com",
            "source": "Website",
        },
    ).json()
    lead_id = created["id"]

    # Partial update changes only status; other fields remain intact
    patch_status = client.patch(f"/leads/{lead_id}", json={"status": "Contacted"})
    assert patch_status.status_code == 200
    updated = patch_status.json()
    assert updated["status"] == "Contacted"
    assert updated["name"] == "Rohan Kulkarni"
    assert updated["phone"] == "+919822233344"
    assert updated["email"] == "rohan@example.com"

    # Explicit null clears optional email
    clear_email = client.patch(f"/leads/{lead_id}", json={"email": None})
    assert clear_email.status_code == 200
    assert clear_email.json()["email"] is None

    # Explicit null on non-nullable fields and invalid empty values fail with 422
    for invalid_patch in [
        {"name": None},
        {"phone": None},
        {"source": None},
        {"status": None},
        {"name": "   "},
        {"phone": ""},
        {"email": ""},
        {"email": "bad-email"},
    ]:
        bad_resp = client.patch(f"/leads/{lead_id}", json=invalid_patch)
        assert bad_resp.status_code == 422


def test_list_leads_search_status_filter_and_pagination(client: TestClient) -> None:
    """GET /leads supports literal wildcard search, status filter, and pagination."""
    # Empty table returns total=0 and total_pages=0
    empty_resp = client.get("/leads")
    assert empty_resp.status_code == 200
    assert empty_resp.json() == {
        "items": [],
        "total": 0,
        "page": 1,
        "limit": 10,
        "total_pages": 0,
    }

    fixtures = [
        {"name": "100% Genuine", "phone": "+919000000001", "source": "WhatsApp", "status": "New"},
        {"name": "Alice_One", "phone": "+919000000002", "source": "Instagram", "status": "New"},
        {"name": "AliceXTwo", "phone": "+919000000003", "source": "Website", "status": "Contacted"},
        {"name": "Vikram Rao", "phone": "+919876543210", "source": "Manual", "status": "New"},
        {"name": "Sneha Patil", "phone": "+919111222333", "source": "Website", "status": "New"},
    ]
    created_ids = set()
    for item in fixtures:
        r = client.post("/leads", json=item)
        assert r.status_code == 201
        created_ids.add(r.json()["id"])

    # Escaped '%' wildcard matches only "100% Genuine"
    pct_resp = client.get("/leads", params={"search": "100%"})
    assert pct_resp.status_code == 200
    assert pct_resp.json()["total"] == 1
    assert pct_resp.json()["items"][0]["name"] == "100% Genuine"

    # Escaped '_' wildcard matches "Alice_One" and NOT "AliceXTwo"
    underscore_resp = client.get("/leads", params={"search": "alice_o"})
    assert underscore_resp.status_code == 200
    assert underscore_resp.json()["total"] == 1
    assert underscore_resp.json()["items"][0]["name"] == "Alice_One"

    # Partial phone search (case-insensitive across name/phone)
    phone_resp = client.get("/leads", params={"search": "98765"})
    assert phone_resp.status_code == 200
    assert phone_resp.json()["total"] == 1
    assert phone_resp.json()["items"][0]["name"] == "Vikram Rao"

    # Filter strictly by status="New" (4 items) and paginate with limit=2
    page1 = client.get("/leads", params={"status": "New", "page": 1, "limit": 2})
    page2 = client.get("/leads", params={"status": "New", "page": 2, "limit": 2})
    assert page1.status_code == 200 and page2.status_code == 200

    p1_data = page1.json()
    p2_data = page2.json()
    assert p1_data["total"] == 4
    assert p1_data["total_pages"] == 2
    assert len(p1_data["items"]) == 2
    assert len(p2_data["items"]) == 2

    p1_ids = {item["id"] for item in p1_data["items"]}
    p2_ids = {item["id"] for item in p2_data["items"]}
    assert p1_ids.isdisjoint(p2_ids)
    assert (p1_ids | p2_ids).issubset(created_ids)
    assert all(item["status"] == "New" for item in p1_data["items"] + p2_data["items"])


def test_delete_lead_removes_record(client: TestClient) -> None:
    """DELETE /leads/{id} returns 204 empty body and subsequent GET returns 404."""
    created = client.post(
        "/leads",
        json={
            "name": "Delete Me",
            "phone": "+919900112233",
            "source": "Manual",
        },
    ).json()
    lead_id = created["id"]

    delete_resp = client.delete(f"/leads/{lead_id}")
    assert delete_resp.status_code == 204
    assert delete_resp.content == b""

    get_after_delete = client.get(f"/leads/{lead_id}")
    assert get_after_delete.status_code == 404


def test_sqlalchemy_error_returns_safe_500(monkeypatch: pytest.MonkeyPatch) -> None:
    """Unhandled SQLAlchemyError returns HTTP 500 without leaking database internals."""

    def failing_list_leads(*args, **kwargs):
        raise SQLAlchemyError("simulated internal connection error")

    monkeypatch.setattr("crud_query.list_leads", failing_list_leads)

    def override_get_db() -> Generator[Session, None, None]:
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    Base.metadata.create_all(bind=test_engine)
    app.dependency_overrides[get_db] = override_get_db
    try:
        error_client = TestClient(app, raise_server_exceptions=False)
        resp = error_client.get("/leads")
        assert resp.status_code == 500
        assert resp.json() == {"detail": "Database error occurred"}
    finally:
        app.dependency_overrides.clear()
        Base.metadata.drop_all(bind=test_engine)
