"""
Authentication Endpoints
========================
You should implement here:

- POST /v1/auth/register: creates a new user (email, full_name, password).
  Store the password hashed (`hash_password`). Return 409 if the email is taken.
- POST /v1/auth/login: validates credentials and returns a JWT
  (`create_access_token(str(user.id))`). Return 401 on invalid credentials.
- GET /v1/auth/me: returns the authenticated user (uses `get_current_user`).

Security helpers are ready in app/core/security.py.

Tip: if you accept the login as form data (`OAuth2PasswordRequestForm`),
the "Authorize" button in Swagger UI works out of the box. If you prefer a
JSON body (`LoginRequest` schema), that is fine too — just document it.
"""

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, get_db
from app.models.user import User
from app.schemas.auth import LoginRequest, RegisterRequest, TokenResponse, UserResponse
from app.services.user_service import create_user_service, login_user_service

router = APIRouter()


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register(payload: RegisterRequest, db: AsyncSession = Depends(get_db)):
    return await create_user_service(payload, db)


@router.post("/login", response_model=TokenResponse, status_code=status.HTTP_200_OK)
async def login(payload: LoginRequest, db: AsyncSession = Depends(get_db)):
    return await login_user_service(payload, db)


@router.get("/me", response_model=UserResponse, status_code=status.HTTP_200_OK)
async def get_me(current_user: User = Depends(get_current_user)):
    return current_user
