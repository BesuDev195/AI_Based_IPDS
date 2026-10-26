"""Database session management with async SQLAlchemy engine.

Works seamlessly with self-hosted PostgreSQL (via asyncpg) or local SQLite.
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
        if any(ph in settings.DATABASE_URL for ph in ["[YOUR-PASSWORD]", "your-password", "your-db-password"]):
            raise ValueError(
                "DATABASE_URL in backend/.env still contains placeholder values. "
                "Please replace them with your actual PostgreSQL connection credentials."
            )

        # Import all models so Base.metadata registers them
        from app.models import NetworkLog, Alert, BlockedIP, User, Agent, PreventionCommand  # noqa: F401

        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        logger.info("Database tables verified / created successfully.")
    except Exception as exc:
        logger.error(f"Failed to initialize database tables: {exc}")
        raise
