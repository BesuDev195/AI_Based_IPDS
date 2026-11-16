"""Unit and integration tests for Sysadmin Authentication & Authorization.
"""

import pytest
from httpx import AsyncClient
from app.models.user import User


@pytest.mark.asyncio
async def test_sysadmin_login_success(client: AsyncClient, sysadmin_user: User):
    """Tests that valid Sysadmin credentials successfully return a JWT access token."""
    payload = {
        "username_or_email": "sysadmin",
        "password": "Admin@NIDPS2026!"
    }
    response = await client.post("/api/v1/auth/login", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"
    assert data["role"] == "SYSADMIN"
    assert data["expires_in_minutes"] > 0


@pytest.mark.asyncio
async def test_sysadmin_login_by_email(client: AsyncClient, sysadmin_user: User):
    """Tests that sysadmin can log in using email address instead of username."""
    payload = {
        "username_or_email": "admin@ai-nidps.local",
        "password": "Admin@NIDPS2026!"
    }
    response = await client.post("/api/v1/auth/login", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["role"] == "SYSADMIN"


@pytest.mark.asyncio
async def test_sysadmin_login_wrong_password(client: AsyncClient, sysadmin_user: User):
    """Tests that incorrect password returns generic 401 error."""
    payload = {
        "username_or_email": "sysadmin",
        "password": "WrongPassword123!"
    }
    response = await client.post("/api/v1/auth/login", json=payload)
    assert response.status_code == 401
    assert "Incorrect username/email or password" in response.json()["detail"]


@pytest.mark.asyncio
async def test_sysadmin_login_nonexistent_user(client: AsyncClient):
    """Tests that non-existent username returns generic 401 error."""
    payload = {
        "username_or_email": "unknown_admin",
        "password": "SomePassword123!"
    }
    response = await client.post("/api/v1/auth/login", json=payload)
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_get_me_authenticated(auth_client: AsyncClient, sysadmin_user: User):
    """Tests that /auth/me returns the Sysadmin profile without sensitive password hash."""
    response = await auth_client.get("/api/v1/auth/me")
    assert response.status_code == 200
    data = response.json()
    assert data["username"] == sysadmin_user.username
    assert data["email"] == sysadmin_user.email
    assert data["role"] == "SYSADMIN"
    assert data["is_active"] is True
    assert "password_hash" not in data


@pytest.mark.asyncio
async def test_get_me_unauthenticated_fails(client: AsyncClient):
    """Tests that accessing /auth/me without a bearer token returns 401 Unauthorized."""
    response = await client.get("/api/v1/auth/me")
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_get_me_invalid_token_fails(client: AsyncClient):
    """Tests that providing a forged or expired token returns 401 Unauthorized."""
    client.headers["Authorization"] = "Bearer invalid.jwt.token"
    response = await client.get("/api/v1/auth/me")
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_sysadmin_logout(auth_client: AsyncClient):
    """Tests that the logout endpoint acknowledges session termination."""
    response = await auth_client.post("/api/v1/auth/logout")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "success"


@pytest.mark.asyncio
async def test_oauth2_form_login(client: AsyncClient, sysadmin_user: User):
    """Tests standard OAuth2 form login for Swagger UI compatibility."""
    form_data = {
        "username": "sysadmin",
        "password": "Admin@NIDPS2026!"
    }
    response = await client.post("/api/v1/auth/login/oauth2", data=form_data)
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"


@pytest.mark.asyncio
async def test_login_sql_wildcard_and_sqli_rejected(client: AsyncClient, sysadmin_user: User):
    """Tests that SQL wildcards (%, _) and SQL injection strings cannot match user accounts."""
    malicious_inputs = [
        "%",
        "sys%",
        "admin%",
        "_",
        "_ysadmin",
        "' OR '1'='1",
        "admin'--",
        "sysadmin' /*",
    ]
    for bad_input in malicious_inputs:
        payload = {
            "username_or_email": bad_input,
            "password": "Admin@NIDPS2026!"
        }
        response = await client.post("/api/v1/auth/login", json=payload)
        assert response.status_code == 401, f"Expected 401 for malicious input: {bad_input}"


@pytest.mark.asyncio
async def test_login_case_insensitivity_preserved(client: AsyncClient, sysadmin_user: User):
    """Tests that exact case-insensitive login still succeeds for valid uppercase/mixed-case input."""
    payload = {
        "username_or_email": "SYSADMIN",
        "password": "Admin@NIDPS2026!"
    }
    response = await client.post("/api/v1/auth/login", json=payload)
    assert response.status_code == 200
    assert "access_token" in response.json()

