"""Optional Supabase Python Client integration.

Provides direct access to Supabase services (Auth, Storage, Realtime) if credentials are provided.
"""

from typing import Optional
from app.config import settings
from app.core.logging import logger

try:
    from supabase import create_client, Client
    SUPABASE_INSTALLED = True
except ImportError:
    SUPABASE_INSTALLED = False
    Client = None  # type: ignore


_supabase_client: Optional[Client] = None


def get_supabase_client() -> Optional[Client]:
    """Returns the singleton Supabase client if configured."""
    global _supabase_client

    if _supabase_client is not None:
        return _supabase_client

    if not SUPABASE_INSTALLED:
        logger.warning("Supabase SDK is not installed. Direct client unavailable.")
        return None

    if not settings.SUPABASE_URL or not settings.SUPABASE_KEY:
        logger.debug("Supabase credentials not configured in environment. Skipping client initialization.")
        return None

    try:
        _supabase_client = create_client(settings.SUPABASE_URL, settings.SUPABASE_KEY)
        logger.info("Supabase client successfully initialized.")
        return _supabase_client
    except Exception as exc:
        logger.error(f"Failed to initialize Supabase client: {exc}")
        return None
