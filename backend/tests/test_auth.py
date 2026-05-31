import pytest

ALICE = {
    "first_name": "Alice",
    "last_name":  "Test",
    "email":      "alice_auth@test.com",
    "password":   "TestPass123!",
}


@pytest.mark.asyncio
async def test_register_success(client):
    resp = await client.post("/v1/auth/register", json=ALICE)
    assert resp.status_code == 201
    body = resp.json()
    assert "user_id" in body
    assert "message" in body


@pytest.mark.asyncio
async def test_register_duplicate_email(client):
    await client.post("/v1/auth/register", json=ALICE)
    resp = await client.post("/v1/auth/register", json=ALICE)
    assert resp.status_code == 409


@pytest.mark.asyncio
async def test_login_success(client):
    await client.post("/v1/auth/register", json=ALICE)
    resp = await client.post("/v1/auth/login", json={
        "email":    ALICE["email"],
        "password": ALICE["password"],
    })
    assert resp.status_code == 200
    data = resp.json()
    assert "access_token"  in data
    assert "refresh_token" in data
    assert data["token_type"] == "Bearer"
    assert data["expires_in"] == 900


@pytest.mark.asyncio
async def test_login_wrong_password(client):
    await client.post("/v1/auth/register", json=ALICE)
    resp = await client.post("/v1/auth/login", json={
        "email": ALICE["email"], "password": "WrongPassword!"
    })
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_login_nonexistent_user(client):
    resp = await client.post("/v1/auth/login", json={
        "email": "nobody@nowhere.com", "password": "irrelevant"
    })
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_refresh_token(client):
    await client.post("/v1/auth/register", json=ALICE)
    login = await client.post("/v1/auth/login", json={
        "email": ALICE["email"], "password": ALICE["password"]
    })
    refresh = login.json()["refresh_token"]

    resp = await client.post("/v1/auth/refresh", json={"refresh_token": refresh})
    assert resp.status_code == 200
    assert "access_token" in resp.json()


@pytest.mark.asyncio
async def test_refresh_with_invalid_token(client):
    resp = await client.post("/v1/auth/refresh", json={"refresh_token": "bogus.token.here"})
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_logout(client):
    await client.post("/v1/auth/register", json=ALICE)
    login = await client.post("/v1/auth/login", json={
        "email": ALICE["email"], "password": ALICE["password"]
    })
    tokens = login.json()

    resp = await client.post(
        "/v1/auth/logout",
        json={"refresh_token": tokens["refresh_token"]},
        headers={"Authorization": f"Bearer {tokens['access_token']}"},
    )
    assert resp.status_code == 200

    # Refresh after logout should fail
    resp2 = await client.post(
        "/v1/auth/refresh",
        json={"refresh_token": tokens["refresh_token"]}
    )
    assert resp2.status_code == 401


@pytest.mark.asyncio
async def test_health_endpoint(client):
    resp = await client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"