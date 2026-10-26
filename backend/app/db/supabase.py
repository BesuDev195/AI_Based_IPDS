"""Legacy Supabase compatibility stub (Deprecated).

The project has migrated to self-hosted local PostgreSQL.
Direct database operations use SQLAlchemy async engine and asyncpg.
"""

from typing import Optional
from app.core.logging import logger

_supabase_client = None


def get_supabase_client() -> Optional[object]:
    """Deprecated stub returning None since database is self-hosted PostgreSQL."""
    return None
