"""Integration tests verifying CRUD, authentication, endpoints, and startup against live local PostgreSQL.
"""

import pytest
import pytest_asyncio
from typing import AsyncGenerator
from httpx import AsyncClient, ASGITransport
from sqlalchemy import select, text
from sqlalchemy.pool import NullPool
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession

from app.config import settings
from app.main import app
from app.api.deps import get_db
from app.models.user import User
from app.models.network_log import NetworkLog
from app.models.alert import Alert
from app.models.blocked_ip import BlockedIP
from app.models.agent import Agent
from app.models.prevention_command import PreventionCommand
from app.services.auth_service import get_auth_service
from app.core.security import hash_password


@pytest_asyncio.fixture(scope="function")
async def pg_engine():
    """Provides an isolated async engine with NullPool per test loop."""
    engine = create_async_engine(settings.DATABASE_URL, poolclass=NullPool, echo=False)
    yield engine
    await engine.dispose()


@pytest_asyncio.fixture(scope="function")
async def pg_session(pg_engine) -> AsyncGenerator[AsyncSession, None]:
    """Provides a fresh database session directly to local PostgreSQL."""
    session_maker = async_sessionmaker(bind=pg_engine, class_=AsyncSession, expire_on_commit=False)
    async with session_maker() as session:
        yield session


@pytest.mark.asyncio
async def test_postgres_connection_and_dialect(pg_engine):
    """Verify engine is running against local PostgreSQL dialect."""
    async with pg_engine.connect() as conn:
        res = await conn.execute(text("SELECT version();"))
        version = res.scalar()
        assert "PostgreSQL" in version
        assert pg_engine.dialect.name == "postgresql"


@pytest.mark.asyncio
async def test_existing_data_and_auth(pg_session: AsyncSession):
    """Verify sysadmin account exists in PostgreSQL and authentication works."""
    auth_service = get_auth_service()
    user = await auth_service.authenticate_user(pg_session, "sysadmin", "123123")
    if not user:
        user = await auth_service.authenticate_user(pg_session, "sysadmin", settings.FIRST_SYSADMIN_PASSWORD)

    assert user is not None
    assert user.username == "sysadmin"
    assert user.role == "SYSADMIN"
    assert user.is_active is True


@pytest.mark.asyncio
async def test_postgres_crud_user_lifecycle(pg_session: AsyncSession):
    """Verify Create, Read, Update, and Delete on PostgreSQL users table."""
    # Create
    new_user = User(
        username="pg_test_analyst",
        email="analyst@pgtest.local",
        password_hash=hash_password("SecurePassword2026!"),
        role="ANALYST",
        is_active=True
    )
    pg_session.add(new_user)
    await pg_session.commit()
    await pg_session.refresh(new_user)
    assert new_user.id is not None
    user_id = new_user.id

    # Read
    stmt = select(User).where(User.id == user_id)
    fetched = (await pg_session.execute(stmt)).scalars().first()
    assert fetched is not None
    assert fetched.username == "pg_test_analyst"

    # Update
    fetched.email = "updated_analyst@pgtest.local"
    await pg_session.commit()
    await pg_session.refresh(fetched)
    assert fetched.email == "updated_analyst@pgtest.local"

    # Delete
    await pg_session.delete(fetched)
    await pg_session.commit()

    # Verify deletion
    verify_stmt = select(User).where(User.id == user_id)
    deleted = (await pg_session.execute(verify_stmt)).scalars().first()
    assert deleted is None


@pytest.mark.asyncio
async def test_postgres_crud_telemetry_and_alerts(pg_session: AsyncSession):
    """Verify NetworkLog and Alert relationships and foreign keys on PostgreSQL."""
    # Create Network Log
    log = NetworkLog(
        source_ip="203.0.113.99",
        destination_ip="10.0.0.1",
        source_port=55123,
        destination_port=80,
        protocol="TCP",
        flow_duration=1.2,
        packet_count=100,
        byte_count=5000,
        prediction="DoS",
        confidence=0.98,
        is_attack=True
    )
    pg_session.add(log)
    await pg_session.commit()
    await pg_session.refresh(log)
    log_id = log.id

    # Create Alert referencing Network Log
    alert = Alert(
        network_log_id=log_id,
        source_ip="203.0.113.99",
        destination_ip="10.0.0.1",
        attack_type="DoS",
        severity="HIGH",
        confidence=0.98,
        action_taken="ALERT_ONLY",
        is_resolved=False,
        description="Test DoS Alert"
    )
    pg_session.add(alert)
    await pg_session.commit()
    await pg_session.refresh(alert)
    alert_id = alert.id

    assert alert.id is not None
    assert alert.network_log_id == log_id

    # Query with join
    stmt = select(Alert).where(Alert.id == alert_id)
    retrieved_alert = (await pg_session.execute(stmt)).scalars().first()
    assert retrieved_alert is not None
    assert retrieved_alert.source_ip == "203.0.113.99"

    # Clean up
    await pg_session.delete(alert)
    await pg_session.delete(log)
    await pg_session.commit()


@pytest.mark.asyncio
async def test_live_fastapi_endpoints_against_postgres(pg_session: AsyncSession):
    """Test actual FastAPI endpoints querying the live PostgreSQL database."""
    async def override_get_db():
        yield pg_session

    app.dependency_overrides[get_db] = override_get_db

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://127.0.0.1:8000") as client:
        # 1. Health check verifies PostgreSQL connection and status
        res = await client.get("/api/v1/health")
        assert res.status_code == 200
        data = res.json()
        assert data["status"] == "online"
        assert data["database"]["status"] == "healthy"
        assert data["database"]["engine"] == "postgresql"

        # 2. Authenticate against PostgreSQL user table
        login_res = await client.post(
            "/api/v1/auth/login",
            json={"username_or_email": "sysadmin", "password": "123123"}
        )
        if login_res.status_code != 200:
            login_res = await client.post(
                "/api/v1/auth/login",
                json={"username_or_email": "sysadmin", "password": settings.FIRST_SYSADMIN_PASSWORD}
            )

        assert login_res.status_code == 200
        token_info = login_res.json()
        token = token_info["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        # 3. Query Alerts from live PostgreSQL
        alerts_res = await client.get("/api/v1/alerts", headers=headers)
        assert alerts_res.status_code == 200
        alerts_data = alerts_res.json()
        assert alerts_data["total"] >= 5
        assert len(alerts_data["items"]) >= 5

        # 4. Query Agents from live PostgreSQL
        agents_res = await client.get("/api/v1/agents", headers=headers)
        assert agents_res.status_code == 200
        agents_data = agents_res.json()
        assert agents_data["total"] >= 1
        assert len(agents_data["items"]) >= 1

        # 5. Query Dashboard Summary from live PostgreSQL
        stats_res = await client.get("/api/v1/stats/summary", headers=headers)
        assert stats_res.status_code == 200
        stats_data = stats_res.json()
        assert stats_data["network_traffic"]["total_events_analyzed"] >= 7
        assert stats_data["network_traffic"]["total_attacks_detected"] >= 5
        assert stats_data["agent_stats"]["total_agents"] >= 1

    app.dependency_overrides.clear()
