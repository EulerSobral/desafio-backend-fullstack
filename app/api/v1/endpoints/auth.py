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

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db, get_current_user
from app.core.security import hash_password, create_access_token, verify_password
from app.models.user import User
from app.schemas.auth import RegisterRequest, UserResponse, LoginRequest, TokenResponse

router = APIRouter()


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def create_user(payload: RegisterRequest, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(User).where(User.email == payload.email)
    )
    existing_user = result.scalar_one_or_none()

    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="O usuário já está cadastrado",
        )

    new_user = User(
        email=payload.email,
        full_name=payload.full_name,
        hashed_password=hash_password(payload.password),
    )

    db.add(new_user)
    await db.commit()
    await db.refresh(new_user)
    return new_user  

@router.post("/login", response_model=TokenResponse, status_code=status.HTTP_200_OK)
async def login_user(payload: LoginRequest, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(User).where(User.email == payload.email)
    )
    existing_user = result.scalar_one_or_none()

    if not existing_user or not verify_password(payload.password, existing_user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Credenciais não autorizadas",
        )

    token = create_access_token(str(existing_user.id))
    return TokenResponse(access_token=token) 

@router.get("/me", response_model=UserResponse, status_code=status.HTTP_200_OK)
async def return_me(current_user: User = Depends(get_current_user)):
    return current_user