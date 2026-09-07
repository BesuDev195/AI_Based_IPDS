"""Pytest configuration and shared async test fixtures.
"""

import pytest
import pytest_asyncio
from typing import AsyncGenerator
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession

from app.main import app
from app.db.base import Base
from app.api.deps import get_db
from app.ml.model_loader import ml_model_loader

# Use in-memory SQLite database for fast, isolated test execution
TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"

test_engine = create_async_engine(
    TEST_DATABASE_URL,
    connect_args={"check_same_thread": False},
    echo=False
)

TestingSessionLocal = async_sessionmaker(
    bind=test_engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False
)


@pytest_asyncio.fixture(scope="session", autouse=True)
async def setup_test_environment():
    """Initializes the ML model loader in fallback mode for testing."""
    ml_model_loader.load()
    yield


@pytest_asyncio.fixture(scope="function")
async def db_session() -> AsyncGenerator[AsyncSession, None]:
    """Provides a clean, isolated database session per test function."""
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with TestingSessionLocal() as session:
        yield session

    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


from datetime import timedelta
from app.core.security import hash_password, create_access_token
from app.models.user import User
from app.schemas.auth import UserRole


@pytest_asyncio.fixture(scope="function")
async def sysadmin_user(db_session: AsyncSession) -> User:
    """Provisions a test sysadmin user in the database."""
    user = User(
        username="sysadmin",
        email="admin@ai-nidps.local",
        password_hash=hash_password("Admin@NIDPS2026!"),
        role=UserRole.SYSADMIN.value,
        is_active=True
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    return user


@pytest_asyncio.fixture(scope="function")
async def admin_token(sysadmin_user: User) -> str:
    """Generates a valid JWT access token for the test sysadmin."""
    return create_access_token(
        data={"sub": str(sysadmin_user.id), "username": sysadmin_user.username, "role": sysadmin_user.role},
        expires_delta=timedelta(minutes=60)
    )


@pytest_asyncio.fixture(scope="function")
async def client(db_session: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    """Provides an AsyncClient bound to the FastAPI app with test DB override."""
    async def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac

    app.dependency_overrides.clear()


@pytest_asyncio.fixture(scope="function")
async def auth_client(client: AsyncClient, admin_token: str) -> AsyncClient:
    """AsyncClient pre-configured with Sysadmin Authorization header."""
    client.headers["Authorization"] = f"Bearer {admin_token}"
    return client
