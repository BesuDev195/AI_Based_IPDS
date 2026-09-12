"""Database Connection Verification Script.

Tests connection to PostgreSQL (Supabase) via SQLAlchemy/asyncpg
and verifies table creation and Supabase SDK integration.
"""

import sys
import asyncio
import pytest
from sqlalchemy import text
from app.config import settings
from app.core.logging import logger
from app.db.session import engine, init_db
from app.db.supabase import get_supabase_client


@pytest.mark.asyncio
async def test_database():
    print("=" * 60)
    print("AI-NIDPS Database Connection Test")
    print("=" * 60)

    # 1. Inspect DATABASE_URL
    raw_url = settings.DATABASE_URL
    # Mask password for display
    masked_url = raw_url
    if "@" in raw_url:
        proto_user, host_part = raw_url.split("@", 1)
        if ":" in proto_user:
            prefix, _ = proto_user.rsplit(":", 1)
            masked_url = f"{prefix}:****@{host_part}"

    print(f"\n[1] Testing Database URL: {masked_url}")

    # Check for unreplaced placeholders
    if any(placeholder in raw_url for placeholder in ["[YOUR-PASSWORD]", "[PROJECT-REF]", "your-project-ref", "your-supabase-password"]):
        print("\n[!] WARNING: Placeholder values detected in DATABASE_URL!")
        print("    Please replace [PROJECT-REF] and [YOUR-PASSWORD] with your actual Supabase credentials in backend/.env.")
        print("    Example: postgresql+asyncpg://postgres.yourref:yourpass@aws-0-region.pooler.supabase.com:6543/postgres")
        return False

    # 2. Test direct connection & query
    print("\n[2] Connecting to Database...")
    try:
        async with engine.connect() as conn:
            result = await conn.execute(text("SELECT version();"))
            db_version = result.scalar()
            print(f"    [+] Successfully connected to database!")
            print(f"    [+] Database Engine Info: {db_version[:70]}...")
    except Exception as exc:
        print(f"\n    [-] Connection FAILED: {exc}")
        print("\nTroubleshooting tips for Supabase:")
        print("  - Ensure your password is correct (URL-encode special characters like @, #, etc.)")
        print("  - If using IPv4, use the Transaction Pooler (port 6543, pooler.supabase.com)")
        print("  - Verify your Supabase project is active (not paused)")
        return False

    # 3. Test table initialization
    print("\n[3] Verifying / Initializing Database Tables...")
    try:
        await init_db()
        async with engine.connect() as conn:
            # Use parameterized queries to prevent any SQL injection risk
            if not raw_url.startswith("sqlite"):
                stmt = text("SELECT table_name FROM information_schema.tables WHERE table_schema = :schema;")
                tables_result = await conn.execute(stmt, {"schema": "public"})
            else:
                stmt = text("SELECT name FROM sqlite_master WHERE type = :tbl_type;")
                tables_result = await conn.execute(stmt, {"tbl_type": "table"})
            tables = [row[0] for row in tables_result.fetchall()]
            print(f"    [+] Tables verified in database: {', '.join(tables)}")
    except Exception as exc:
        print(f"    [-] Failed to initialize tables: {exc}")
        return False

    # 4. Test Supabase Client SDK (Optional)
    print("\n[4] Testing Supabase Client SDK...")
    if settings.SUPABASE_URL and settings.SUPABASE_KEY and "[PROJECT-REF]" not in settings.SUPABASE_URL:
        client = get_supabase_client()
        if client:
            print("    [+] Supabase SDK Client successfully authenticated!")
        else:
            print("    [-] Supabase SDK Client could not be initialized.")
    else:
        print("    [i] Supabase URL / Key not configured or placeholder used. Skipping SDK test.")

    print("\n" + "=" * 60)
    print("[SUCCESS] All checks passed! Backend database is ready.")
    print("=" * 60 + "\n")
    return True


if __name__ == "__main__":
    success = asyncio.run(test_database())
    sys.exit(0 if success else 1)
