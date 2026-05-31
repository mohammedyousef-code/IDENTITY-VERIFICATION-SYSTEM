import pytest


@pytest.mark.asyncio
async def test_get_me_unauthenticated(client):
    """Accessing /users/me without token returns 422 (missing header)."""
    resp = await client.get("/v1/users/me")
    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_get_me_with_invalid_token(client):
    """Invalid Bearer token returns 401."""
    resp = await client.get(
        "/v1/users/me",
        headers={"Authorization": "Bearer invalidtoken123"}
    )
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_register_and_get_me(client):
    """Register, login, then access /auth/me successfully."""
    # Register
    reg = await client.post("/v1/auth/register", json={
        "first_name": "Bob",
        "last_name":  "Test",
        "email":      "bob_users@test.com",
        "password":   "BobPass123!",
    })
    assert reg.status_code == 201

    # Login
    login = await client.post("/v1/auth/login", json={
        "email":    "bob_users@test.com",
        "password": "BobPass123!",
    })
    assert login.status_code == 200
    token = login.json()["access_token"]

    # Get profile
    me = await client.get(
        "/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"}
    )
    assert me.status_code == 200
    data = me.json()
    assert data["email"] == "bob_users@test.com"
    assert data["first_name"] == "Bob"


@pytest.mark.asyncio
async def test_update_profile(client):
    """Register, login, then update first_name."""
    await client.post("/v1/auth/register", json={
        "first_name": "Charlie",
        "last_name":  "Test",
        "email":      "charlie@test.com",
        "password":   "CharliePass123!",
    })
    login = await client.post("/v1/auth/login", json={
        "email": "charlie@test.com", "password": "CharliePass123!"
    })
    token = login.json()["access_token"]

    update = await client.put(
        "/v1/users/me",
        json={"first_name": "Carlos"},
        headers={"Authorization": f"Bearer {token}"}
    )
    assert update.status_code == 200
    assert update.json()["first_name"] == "Carlos"


@pytest.mark.asyncio
async def test_admin_endpoint_forbidden_for_user(client):
    """A regular user cannot access admin endpoints."""
    await client.post("/v1/auth/register", json={
        "first_name": "Dave",
        "last_name":  "Test",
        "email":      "dave@test.com",
        "password":   "DavePass123!",
    })
    login = await client.post("/v1/auth/login", json={
        "email": "dave@test.com", "password": "DavePass123!"
    })
    token = login.json()["access_token"]

    resp = await client.get(
        "/v1/admin/users",
        headers={"Authorization": f"Bearer {token}"}
    )
    assert resp.status_code == 403


@pytest.mark.asyncio
async def test_history_empty_for_new_user(client):
    """New user has empty verification history."""
    await client.post("/v1/auth/register", json={
        "first_name": "Eve",
        "last_name":  "Test",
        "email":      "eve@test.com",
        "password":   "EvePass123!",
    })
    login = await client.post("/v1/auth/login", json={
        "email": "eve@test.com", "password": "EvePass123!"
    })
    token = login.json()["access_token"]

    resp = await client.get(
        "/v1/history",
        headers={"Authorization": f"Bearer {token}"}
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["total"] == 0
    assert data["data"] == []