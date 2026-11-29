"""
Serviços de usuário e autenticação utilizados pelos endpoints em app/api/v1/endpoints/auth.py.
"""

import logging

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import create_access_token, hash_password, verify_password
from app.models.user import User
from app.schemas.auth import LoginRequest, RegisterRequest, TokenResponse

logger = logging.getLogger(__name__)


async def create_user_service(payload: RegisterRequest, db: AsyncSession) -> User:
    result = await db.execute(
        select(User).where(User.email == payload.email)
    )
    existing_user = result.scalar_one_or_none()

    if existing_user:
        logger.warning(
            "user_register_conflict",
            extra={"email": payload.email},
        )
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

    logger.info(
        "user_registered",
        extra={
            "user_id": str(new_user.id),
            "email": new_user.email,
        },
    )
    return new_user


async def login_user_service(payload: LoginRequest, db: AsyncSession) -> TokenResponse:
    result = await db.execute(
        select(User).where(User.email == payload.email)
    )
    existing_user = result.scalar_one_or_none()

    if not existing_user or not verify_password(
        payload.password, existing_user.hashed_password
    ):
        logger.warning(
            "user_login_failed",
            extra={"email": payload.email},
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Credenciais não autorizadas",
        )

    token = create_access_token(str(existing_user.id))
    logger.info(
        "user_login_succeeded",
        extra={
            "user_id": str(existing_user.id),
            "email": existing_user.email,
        },
    )
    return TokenResponse(access_token=token)
