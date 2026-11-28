"""
Shared Dependencies (Dependency Injection)
==========================================
FastAPI dependencies used across routes via `Depends(...)`.

`get_db()` is already implemented. You must implement `get_current_user()`.
"""
import uuid
import jwt
from collections.abc import AsyncGenerator
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import async_session_maker
from app.core.security import decode_access_token
from app.models.user import User

# Tells FastAPI/Swagger where the token comes from. Thanks to this, the
# "Authorize" button in Swagger UI (/docs) works with your login endpoint.
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/v1/auth/login")


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Yield an async database session and close it at the end of the request."""
    async with async_session_maker() as session:
        yield session

async def get_current_user(token: str = Depends(oauth2_scheme),  
                           db: AsyncSession = Depends(get_db)) -> User:  

    try: 
        payload = decode_access_token(token) 
        user_id_str: str | None = payload.get("sub") 
        if user_id_str is None: 
            raise HTTPException(
                        status_code=status.HTTP_401_UNAUTHORIZED,
                        detail="Credenciais não econtradas. Tente novamente!",
                    ) 
        user_id = uuid.UUID(user_id_str) 
    except (jwt.InvalidTokenError, ValueError): 
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Sessão expirada. Tente novamente!",
        ) 

    querry = await db.execute(select(User).where(User.id == user_id)) 
    user = querry.scalar_one_or_none() 

    if not user or not user.is_active: 
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Usuário inativo. Crie outra conta e tente novamente!",
        ) 
    
    return user    


