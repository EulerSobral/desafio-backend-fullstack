"""
Authentication Tests
=====================
Tests user registration, duplicate email detection, JWT login, and protected routes.
"""

from httpx import AsyncClient

from app.models.user import User


async def test_register_success(async_client: AsyncClient) -> None:
    """New user is created with status 201 and returns public user fields."""
    payload = {
        "email": "newuser@example.com",
        "full_name": "New User",
        "password": "strongpassword123",
    }
    response = await async_client.post("/v1/auth/register", json=payload)

    assert response.status_code == 201
    data = response.json()
    assert data["email"] == payload["email"]
    assert data["full_name"] == payload["full_name"]
    assert "id" in data
    assert "created_at" in data
    assert "password" not in data
    assert "hashed_password" not in data


async def test_register_duplicated_email(
    async_client: AsyncClient, user: User
) -> None:
    """Registering with an already existing email returns 409 Conflict."""
    payload = {
        "email": user.email,
        "full_name": "Duplicate User",
        "password": "password123",
    }
    response = await async_client.post("/v1/auth/register", json=payload)

    assert response.status_code == 409


async def test_login_success(async_client: AsyncClient, user: User) -> None:
    """Valid credentials return 200 and a bearer JWT access token."""
    payload = {
        "email": user.email,
        "password": "password123",
    }
    response = await async_client.post("/v1/auth/login", json=payload)

    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert isinstance(data["access_token"], str)
    assert len(data["access_token"]) > 10
    assert data["token_type"] == "bearer"


async def test_login_invalid_credentials(
    async_client: AsyncClient, user: User
) -> None:
    """Wrong password returns 401 Unauthorized."""
    payload = {
        "email": user.email,
        "password": "wrongpassword",
    }
    response = await async_client.post("/v1/auth/login", json=payload)

    assert response.status_code == 401


async def test_protected_route_without_token(async_client: AsyncClient) -> None:
    """Accessing protected endpoints without a Bearer token returns 401."""
    me_response = await async_client.get("/v1/auth/me")
    tasks_response = await async_client.get("/v1/tasks/")

    assert me_response.status_code == 401
    assert tasks_response.status_code == 401


async def test_get_me_authenticated(
    async_client: AsyncClient, user: User, auth_headers: dict[str, str]
) -> None:
    """GET /v1/auth/me returns the currently authenticated user."""
    response = await async_client.get("/v1/auth/me", headers=auth_headers)

    assert response.status_code == 200
    data = response.json()
    assert data["id"] == str(user.id)
    assert data["email"] == user.email
    assert data["full_name"] == user.full_name
