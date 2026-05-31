import pytest


# ── Helpers ──────────────────────────────────────────────────────
REGISTER_PAYLOAD = {
    "first_name": "Bob",
    "last_name":  "Test",
    "email":      "bob_users@test.com",
    "password":   "TestPass123!",
}


async def _get_token(client) -> str:
    """Register + login, return access_token."""
    await client.post("/v1/auth/register", json=REGISTER_PAYLOAD)
    resp = await client.post(
        "/v1/auth/login",
        json={"email": REGISTER_PAYLOAD["email"], "password": REGISTER_PAYLOAD["password"]},
    )
    return resp.json()["access_token"]


# ── Tests ─────────────────────────────────────────────────────────
@pytest.mark.asyncio
async def test_get_my_profile(client):
    """Authenticated user can fetch their own profile."""
    token = await _get_token(client)
    resp = await client.get(
        "/v1/users/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["email"] == REGISTER_PAYLOAD["email"]
    assert data["first_name"] == REGISTER_PAYLOAD["first_name"]
    assert "password_hash" not in data  # must never be exposed


@pytest.mark.asyncio
async def test_get_profile_unauthenticated(client):
    """Unauthenticated request must be rejected."""
    resp = await client.get("/v1/users/me")
    assert resp.status_code == 422  # missing Authorization header → Pydantic/FastAPI 422


@pytest.mark.asyncio
async def test_get_profile_invalid_token(client):
    """Invalid JWT must return 401."""
    resp = await client.get(
        "/v1/users/me",
        headers={"Authorization": "Bearer this.is.not.valid"},
    )
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_update_profile(client):
    """User can update first_name and last_name."""
    token = await _get_token(client)
    resp = await client.put(
        "/v1/users/me",
        json={"first_name": "Robert", "last_name": "Updated"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 200
    assert resp.json()["first_name"] == "Robert"
    assert resp.json()["last_name"] == "Updated"


@pytest.mark.asyncio
async def test_update_profile_partial(client):
    """Partial update — only first_name provided, last_name unchanged."""
    token = await _get_token(client)

    # Set a known last name first
    await client.put(
        "/v1/users/me",
        json={"first_name": "Bob", "last_name": "Original"},
        headers={"Authorization": f"Bearer {token}"},
    )

    # Now update only first_name
    resp = await client.put(
        "/v1/users/me",
        json={"first_name": "NewName"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 200
    assert resp.json()["first_name"] == "NewName"
    assert resp.json()["last_name"] == "Original"


@pytest.mark.asyncio
async def test_face_enrollment_status_default(client):
    """Newly registered user has face_enrolled = False."""
    token = await _get_token(client)
    resp = await client.get(
        "/v1/faces/status",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 200
    assert resp.json()["face_enrolled"] is False
    assert resp.json()["status"] == "PENDING"


@pytest.mark.asyncio
async def test_verify_without_enrollment(client):
    """Verification without a stored template returns 404."""
    token = await _get_token(client)

    # Minimal valid base64 JPEG (1×1 white pixel) — just to pass the request body validation
    tiny_jpeg = (
        "data:image/jpeg;base64,"
        "/9j/4AAQSkZJRgABAQEASABIAAD/2wBDAAgGBgcGBQgHBwcJCQgKDBQNDAsLDBkSEw8U"
        "HRofHh0aHBwgJC4nICIsIxwcKDcpLDAxNDQ0Hyc5PTgyPC4zNDL/2wBDAQkJCQwLDBgN"
        "DRgyIRwhMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIy"
        "MjL/wAARCAABAAEDASIAAhEBAxEB/8QAFgABAQEAAAAAAAAAAAAAAAAABgUEB"
        "/8QAIRAAAQMEAgMAAAAAAAAAAAAAAQIDBAAFERIhQVH/xAAUAQEAAAAAAAAAAAAAAAAAAAAA"
        "/8QAFBEBAAAAAAAAAAAAAAAAAAAAAP/aAAwDAQACEQMRAD8Amk2pa5Q2ZHkuNpK0lWUp"
        "gEkAn3oqUpI6D5ooor/2Q=="
    )

    resp = await client.post(
        "/v1/faces/verify",
        json={"image": tiny_jpeg},
        headers={"Authorization": f"Bearer {token}"},
    )
    # Either 404 (no template) or 422 (face not detected in tiny image) — both are correct
    assert resp.status_code in (404, 422)


@pytest.mark.asyncio
async def test_admin_endpoint_requires_admin_role(client):
    """Regular user cannot access /admin/users."""
    token = await _get_token(client)
    resp = await client.get(
        "/v1/admin/users",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 403


@pytest.mark.asyncio
async def test_audit_log_requires_admin(client):
    """Regular user cannot access the audit log."""
    token = await _get_token(client)
    resp = await client.get(
        "/v1/admin/audit-log",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 403


@pytest.mark.asyncio
async def test_admin_stats_requires_admin(client):
    """Regular user cannot access admin stats."""
    token = await _get_token(client)
    resp = await client.get(
        "/v1/admin/stats",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 403