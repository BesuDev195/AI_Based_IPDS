"""Tests for Prevention Command lifecycle and Agent Command communication.
"""

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_agent_command_lifecycle(auth_client: AsyncClient, client: AsyncClient):
    """Verifies the complete command cycle: PENDING -> SENT -> EXECUTED."""
    # 1. Register agent
    reg_resp = await auth_client.post("/api/v1/agents/register", json={
        "name": "edge-firewall-01",
        "ip_address": "192.0.2.100"
    })
    assert reg_resp.status_code == 201
    agent_id = reg_resp.json()["id"]
    api_key = reg_resp.json()["api_key"]

    # 2. Block an IP (queues PENDING PreventionCommand)
    target_ip = "203.0.113.99"
    block_resp = await auth_client.post("/api/v1/prevention/block", json={
        "ip_address": target_ip,
        "reason": "Hostile scan attack"
    })
    assert block_resp.status_code == 201

    # 3. Agent polls pending commands -> status transitions to SENT
    fetch_resp = await client.get(
        "/api/v1/agent/commands/pending",
        headers={"X-Agent-Key": api_key}
    )
    assert fetch_resp.status_code == 200
    commands = fetch_resp.json()
    assert len(commands) >= 1
    cmd = next(c for c in commands if c["target_ip"] == target_ip)
    assert cmd["status"] == "SENT"
    assert "iptables -I INPUT -s 203.0.113.99 -j DROP" in cmd["rule_command"]

    # 4. Agent reports execution status: EXECUTED
    cmd_id = cmd["id"]
    report_resp = await client.post(
        f"/api/v1/agent/commands/{cmd_id}/status",
        headers={"X-Agent-Key": api_key},
        json={"status": "EXECUTED"}
    )
    assert report_resp.status_code == 200
    assert report_resp.json()["status"] == "EXECUTED"

    # 5. Sysadmin audits commands list
    audit_resp = await auth_client.get(f"/api/v1/prevention/commands?status=EXECUTED")
    assert audit_resp.status_code == 200
    audit_data = audit_resp.json()
    assert any(c["id"] == cmd_id for c in audit_data["items"])
