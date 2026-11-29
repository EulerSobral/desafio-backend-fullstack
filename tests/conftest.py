"""
Test Configuration & Fixtures
==============================
Configures an isolated database transaction per test (rolled back at teardown),
overrides FastAPI's `get_db` dependency, and provides ready-to-use user and
authentication fixtures.
"""

from collections.abc import AsyncGenerator
import os
import socket

from httpx import ASGITransport, AsyncClient
import pytest
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, create_async_engine
from sqlalchemy.pool import NullPool

from app.api.deps import get_db
from app.config import settings
from app.core.security import create_access_token, hash_password
from app.main import app
from app.models import Base, User


def _resolve_test_database_url() -> str:
    """Resolve the database URL for tests inside Docker or directly on the host."""
    url = os.getenv("TEST_DATABASE_URL", settings.DATABASE_URL)
    if "@db:" in url:
        try:
            socket.gethostbyname("db")
        except socket.gaierror:
            host_port = os.getenv("POSTGRES_HOST_PORT", "5433")
            url = url.replace("@db:5432", f"@localhost:{host_port}")
    return url


TEST_DATABASE_URL = _resolve_test_database_url()


@pytest.fixture
async def test_engine() -> AsyncGenerator[AsyncEngine, None]:
    """Create a per-test async engine with NullPool to avoid event loop conflicts."""
    engine = create_async_engine(TEST_DATABASE_URL, echo=False, poolclass=NullPool)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    try:
        yield engine
    finally:
        await engine.dispose()


@pytest.fixture
async def db_session(test_engine: AsyncEngine) -> AsyncGenerator[AsyncSession, None]:
    """Yield a database session wrapped in a transaction that rolls back after each test."""
    async with test_engine.connect() as conn:
        trans = await conn.begin()
        session = AsyncSession(
            bind=conn,
            expire_on_commit=False,
            join_transaction_mode="create_savepoint",
        )
        try:
            yield session
        finally:
            await session.close()
            await trans.rollback()


@pytest.fixture
async def async_client(
    db_session: AsyncSession,
) -> AsyncGenerator[AsyncClient, None]:
    """HTTP client that calls the FastAPI app in-process using the isolated test session."""

    async def _override_get_db() -> AsyncGenerator[AsyncSession, None]:
        yield db_session

    app.dependency_overrides[get_db] = _override_get_db
    try:
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            yield client
    finally:
        app.dependency_overrides.clear()


@pytest.fixture
async def user(db_session: AsyncSession) -> User:
    """Primary authenticated user for tests."""
    test_user = User(
        email="user@example.com",
        full_name="Test User",
        hashed_password=hash_password("password123"),
    )
    db_session.add(test_user)
    await db_session.commit()
    await db_session.refresh(test_user)
    return test_user


@pytest.fixture
async def other_user(db_session: AsyncSession) -> User:
    """Secondary user for data isolation tests."""
    second_user = User(
        email="other@example.com",
        full_name="Other User",
        hashed_password=hash_password("password123"),
    )
    db_session.add(second_user)
    await db_session.commit()
    await db_session.refresh(second_user)
    return second_user


@pytest.fixture
def auth_headers(user: User) -> dict[str, str]:
    """Authorization headers with a valid Bearer JWT for `user`."""
    token = create_access_token(str(user.id))
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def other_auth_headers(other_user: User) -> dict[str, str]:
    """Authorization headers with a valid Bearer JWT for `other_user`."""
    token = create_access_token(str(other_user.id))
    return {"Authorization": f"Bearer {token}"}
