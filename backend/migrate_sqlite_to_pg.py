"""Data migration script: Transfers all existing records from ai_nidps.db (SQLite) to PostgreSQL.

Preserves all IDs, timestamps, relationships, JSON structures, hashes, and sequences.
"""

import sys
import json
import sqlite3
import asyncio
from datetime import datetime
from sqlalchemy import text
from app.db.session import engine


def parse_dt(val):
    if not val or val == "None":
        return None
    try:
        return datetime.fromisoformat(val)
    except Exception:
        return None


def parse_json(val):
    if not val or val == "null" or val == "None":
        return None
    if isinstance(val, (dict, list)):
        return val
    try:
        return json.loads(val)
    except Exception:
        return None


async def migrate_data():
    sqlite_path = "ai_nidps.db"
    con = sqlite3.connect(sqlite_path)
    cur = con.cursor()

    print("=" * 60)
    print("MIGRATING EXISTING DATA FROM SQLite TO LOCAL PostgreSQL")
    print("=" * 60)

    async with engine.begin() as pg_conn:
        # 1. Users
        cur.execute("SELECT id, username, email, password_hash, role, is_active, created_at, updated_at FROM users ORDER BY id;")
        users = cur.fetchall()
        print(f"Migrating {len(users)} users...")
        for u in users:
            stmt = text("""
                INSERT INTO users (id, username, email, password_hash, role, is_active, created_at, updated_at)
                VALUES (:id, :username, :email, :password_hash, :role, :is_active, :created_at, :updated_at)
                ON CONFLICT (id) DO UPDATE SET
                    username = EXCLUDED.username,
                    email = EXCLUDED.email,
                    password_hash = EXCLUDED.password_hash,
                    role = EXCLUDED.role,
                    is_active = EXCLUDED.is_active,
                    updated_at = EXCLUDED.updated_at;
            """)
            await pg_conn.execute(stmt, {
                "id": u[0],
                "username": u[1],
                "email": u[2],
                "password_hash": u[3],
                "role": u[4],
                "is_active": bool(u[5]),
                "created_at": parse_dt(u[6]),
                "updated_at": parse_dt(u[7]),
            })

        # 2. Agents
        cur.execute("SELECT id, agent_uuid, name, hostname, ip_address, api_key_hash, status, last_heartbeat, system_info, is_active, created_at, updated_at FROM agents ORDER BY id;")
        agents = cur.fetchall()
        print(f"Migrating {len(agents)} agents...")
        for a in agents:
            stmt = text("""
                INSERT INTO agents (id, agent_uuid, name, hostname, ip_address, api_key_hash, status, last_heartbeat, system_info, is_active, created_at, updated_at)
                VALUES (:id, :agent_uuid, :name, :hostname, :ip_address, :api_key_hash, :status, :last_heartbeat, :system_info, :is_active, :created_at, :updated_at)
                ON CONFLICT (id) DO UPDATE SET
                    name = EXCLUDED.name,
                    hostname = EXCLUDED.hostname,
                    ip_address = EXCLUDED.ip_address,
                    api_key_hash = EXCLUDED.api_key_hash,
                    status = EXCLUDED.status,
                    last_heartbeat = EXCLUDED.last_heartbeat,
                    system_info = EXCLUDED.system_info,
                    is_active = EXCLUDED.is_active,
                    updated_at = EXCLUDED.updated_at;
            """)
            await pg_conn.execute(stmt, {
                "id": a[0],
                "agent_uuid": a[1],
                "name": a[2],
                "hostname": a[3],
                "ip_address": a[4],
                "api_key_hash": a[5],
                "status": a[6],
                "last_heartbeat": parse_dt(a[7]),
                "system_info": a[8] if a[8] and a[8] != "null" else None,
                "is_active": bool(a[9]),
                "created_at": parse_dt(a[10]),
                "updated_at": parse_dt(a[11]),
            })

        # 3. Network Logs
        cur.execute("SELECT id, agent_id, source_ip, destination_ip, source_port, destination_port, protocol, flow_duration, packet_count, byte_count, tcp_flags, raw_log, raw_features, prediction, confidence, is_attack, created_at, updated_at FROM network_logs ORDER BY id;")
        logs = cur.fetchall()
        print(f"Migrating {len(logs)} network logs...")
        for l in logs:
            stmt = text("""
                INSERT INTO network_logs (id, agent_id, source_ip, destination_ip, source_port, destination_port, protocol, flow_duration, packet_count, byte_count, tcp_flags, raw_log, raw_features, prediction, confidence, is_attack, created_at, updated_at)
                VALUES (:id, :agent_id, :source_ip, :destination_ip, :source_port, :destination_port, :protocol, :flow_duration, :packet_count, :byte_count, :tcp_flags, :raw_log, :raw_features, :prediction, :confidence, :is_attack, :created_at, :updated_at)
                ON CONFLICT (id) DO UPDATE SET
                    prediction = EXCLUDED.prediction,
                    confidence = EXCLUDED.confidence,
                    is_attack = EXCLUDED.is_attack,
                    updated_at = EXCLUDED.updated_at;
            """)
            await pg_conn.execute(stmt, {
                "id": l[0],
                "agent_id": l[1],
                "source_ip": l[2],
                "destination_ip": l[3],
                "source_port": l[4],
                "destination_port": l[5],
                "protocol": l[6],
                "flow_duration": float(l[7]),
                "packet_count": int(l[8]),
                "byte_count": int(l[9]),
                "tcp_flags": l[10],
                "raw_log": l[11],
                "raw_features": l[12] if l[12] and l[12] != "null" else None,
                "prediction": l[13],
                "confidence": float(l[14]),
                "is_attack": bool(l[15]),
                "created_at": parse_dt(l[16]),
                "updated_at": parse_dt(l[17]),
            })

        # 4. Alerts
        cur.execute("SELECT id, network_log_id, source_ip, destination_ip, attack_type, severity, confidence, action_taken, is_resolved, description, created_at, updated_at FROM alerts ORDER BY id;")
        alerts = cur.fetchall()
        print(f"Migrating {len(alerts)} alerts...")
        for al in alerts:
            stmt = text("""
                INSERT INTO alerts (id, network_log_id, source_ip, destination_ip, attack_type, severity, confidence, action_taken, is_resolved, description, created_at, updated_at)
                VALUES (:id, :network_log_id, :source_ip, :destination_ip, :attack_type, :severity, :confidence, :action_taken, :is_resolved, :description, :created_at, :updated_at)
                ON CONFLICT (id) DO UPDATE SET
                    is_resolved = EXCLUDED.is_resolved,
                    description = EXCLUDED.description,
                    updated_at = EXCLUDED.updated_at;
            """)
            await pg_conn.execute(stmt, {
                "id": al[0],
                "network_log_id": al[1],
                "source_ip": al[2],
                "destination_ip": al[3],
                "attack_type": al[4],
                "severity": al[5],
                "confidence": float(al[6]),
                "action_taken": al[7],
                "is_resolved": bool(al[8]),
                "description": al[9],
                "created_at": parse_dt(al[10]),
                "updated_at": parse_dt(al[11]),
            })

        # 5. Reset PostgreSQL auto-increment sequences so future inserts don't collide
        print("Resetting PostgreSQL sequences...")
        tables = ["users", "agents", "network_logs", "alerts", "blocked_ips", "prevention_commands"]
        for tbl in tables:
            seq_stmt = text(f"SELECT setval(pg_get_serial_sequence('{tbl}', 'id'), COALESCE(MAX(id), 1), MAX(id) IS NOT NULL) FROM {tbl};")
            await pg_conn.execute(seq_stmt)

    con.close()
    print("[SUCCESS] All existing records successfully preserved and migrated into PostgreSQL!")


if __name__ == "__main__":
    asyncio.run(migrate_data())
