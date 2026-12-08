"""Database Connection & Integrity Verification Script.

Tests connection to self-hosted PostgreSQL via SQLAlchemy/asyncpg,
verifies table creation, integrity of existing records, and query capability.
"""

import sys
import asyncio
from sqlalchemy import text
from app.config import settings
from app.db.session import engine, init_db


async def test_database():
    print("=" * 60)
    print("AI-NIDPS Self-Hosted PostgreSQL Connection Test")
    print("=" * 60)

    # 1. Inspect DATABASE_URL
    raw_url = settings.DATABASE_URL
    masked_url = raw_url
    if "@" in raw_url:
        proto_user, host_part = raw_url.split("@", 1)
        if ":" in proto_user:
            prefix, _ = proto_user.rsplit(":", 1)
            masked_url = f"{prefix}:****@{host_part}"

    print(f"\n[1] Testing Database URL: {masked_url}")

    # Check for unreplaced placeholders
    if any(ph in raw_url for ph in ["[YOUR-PASSWORD]", "your-password"]):
        print("\n[!] WARNING: Placeholder values detected in DATABASE_URL!")
        print("    Please replace placeholders with your actual PostgreSQL credentials in backend/.env.")
        return False

    # 2. Test direct connection & PostgreSQL engine info
    print("\n[2] Connecting to PostgreSQL...")
    try:
        async with engine.connect() as conn:
            result = await conn.execute(text("SELECT version();"))
            db_version = result.scalar()
            print("    [+] Successfully connected to PostgreSQL!")
            print(f"    [+] Engine Info: {db_version[:70]}...")
    except Exception as exc:
        print(f"\n    [-] Connection FAILED: {exc}")
        print("\nTroubleshooting tips for local PostgreSQL:")
        print("  - Ensure Docker container or local service is running (e.g. docker ps)")
        print("  - Check host/port in DATABASE_URL (default: localhost:5432)")
        print("  - Ensure database 'ai_nidps_db' exists")
        return False

    # 3. Test table initialization & schema verification
    print("\n[3] Verifying Database Tables & Schema...")
    try:
        await init_db()
        async with engine.connect() as conn:
            stmt = text("SELECT table_name FROM information_schema.tables WHERE table_schema = 'public' ORDER BY table_name;")
            tables_result = await conn.execute(stmt)
            tables = [row[0] for row in tables_result.fetchall() if row[0] != "alembic_version"]
            print(f"    [+] Tables verified in PostgreSQL: {', '.join(tables)}")

            required_tables = ["users", "agents", "network_logs", "alerts", "blocked_ips", "prevention_commands"]
            for rt in required_tables:
                if rt not in tables:
                    print(f"    [-] Missing required table: {rt}")
                    return False
    except Exception as exc:
        print(f"    [-] Failed to initialize/verify tables: {exc}")
        return False

    # 4. Verify existing records and integrity
    print("\n[4] Verifying Migrated Data & Record Counts...")
    try:
        async with engine.connect() as conn:
            for tbl in ["users", "agents", "network_logs", "alerts", "blocked_ips", "prevention_commands"]:
                count_res = await conn.execute(text(f"SELECT COUNT(*) FROM {tbl};"))
                count = count_res.scalar()
                print(f"    [+] Table '{tbl}': {count} record(s)")

            # Verify admin user exists
            user_res = await conn.execute(text("SELECT username, email, role, is_active FROM users WHERE username = 'sysadmin';"))
            admin_row = user_res.fetchone()
            if admin_row:
                print(f"    [+] Sysadmin user verified: {admin_row[0]} ({admin_row[1]}) [Role: {admin_row[2]}, Active: {admin_row[3]}]")
            else:
                print("    [-] Sysadmin user not found!")
                return False
    except Exception as exc:
        print(f"    [-] Data verification failed: {exc}")
        return False

    print("\n" + "=" * 60)
    print("[SUCCESS] All checks passed! Self-hosted PostgreSQL is ready.")
    print("=" * 60 + "\n")
    return True


if __name__ == "__main__":
    success = asyncio.run(test_database())
    sys.exit(0 if success else 1)
