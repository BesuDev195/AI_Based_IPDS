"""Database session management with async SQLAlchemy engine.

Works seamlessly with Supabase PostgreSQL (via asyncpg) or local SQLite.
"""

from typing import AsyncGenerator
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine
)
from app.config import settings
from app.core.logging import logger
from app.db.base import Base

# Engine configuration
connect_args = {}
if settings.DATABASE_URL.startswith("sqlite"):
    connect_args["check_same_thread"] = False
elif "pooler.supabase.com" in settings.DATABASE_URL or ":6543" in settings.DATABASE_URL:
    # NOTE ON SQL INJECTION & PARAMETERIZATION:
    # Supabase Transaction Pooler (PgBouncer/Supavisor on port 6543) requires setting
    # statement_cache_size=0 because PgBouncer multiplexes backend server connections.
    # IMPORTANT: This disables the client-side *cache* of prepared statement handles,
    # NOT parameterization. All queries executed through SQLAlchemy and asyncpg continue
    # to use strict protocol-level bind parameters ($1, $2, ...), ensuring complete
    # protection against SQL injection (SQLI).
    connect_args["statement_cache_size"] = 0
    connect_args["prepared_statement_cache_size"] = 0

engine = create_async_engine(
    settings.DATABASE_URL,
    echo=False,
    connect_args=connect_args,
    pool_pre_ping=True,
    # Standard connection pool settings (for PostgreSQL)
    **({} if settings.DATABASE_URL.startswith("sqlite") else {"pool_size": 10, "max_overflow": 20})
)

# Async session factory
AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False
)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Dependency generator yielding an async database session per request."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


async def init_db() -> None:
    """Initializes database tables defined in SQLAlchemy models.

    Safe to run on startup. In production, Alembic migrations can be used.
    """
    try:
        # Check for placeholder credentials
        if any(ph in settings.DATABASE_URL for ph in ["[PROJECT-REF]", "[YOUR-PASSWORD]", "[REGION]", "your-project-ref"]):
            raise ValueError(
                "DATABASE_URL in backend/.env still contains placeholder values ('[PROJECT-REF]', '[YOUR-PASSWORD]', '[REGION]'). "
                "Please replace them with your actual Supabase connection string from the Supabase Dashboard."
            )

        # Import models so Base.metadata knows about them
        from app.models import network_log, alert, blocked_ip, user  # noqa: F401

        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        logger.info("Database tables verified / created successfully.")
    except Exception as exc:
        logger.error(f"Failed to initialize database tables: {exc}")
        raise
