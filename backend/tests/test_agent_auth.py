"""Tests for Target Server IPDS Agent registration, authentication, and lifecycle.
"""

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_agent_registration_by_sysadmin(auth_client: AsyncClient):
    """Verifies that an administrator can enroll an IPDS Agent and receive credentials."""
    payload = {
        "name": "target-server-web01",
        "ip_address": "192.0.2.50",
        "hostname": "target-web-01.local",
        "system_info": {"os": "Ubuntu 24.04", "iptables": "v1.8.10"}
    }
    response = await auth_client.post("/api/v1/agents/register", json=payload)
    assert response.status_code == 201
    data = response.json()

    assert data["name"] == "target-server-web01"
    assert data["ip_address"] == "192.0.2.50"
    assert "api_key" in data
    assert data["api_key"].startswith("ipds_agent_")
    # 192.0.2.50 is an unreachable documentation IP, so ping sets it to OFF
    assert data["status"] == "OFF"


@pytest.mark.asyncio
async def test_agent_registration_reachable_ip(auth_client: AsyncClient):
    """Verifies that an agent with reachable IP (e.g., 127.0.0.1) enrolls as ACTIVE."""
    payload = {
        "name": "local-sensor",
        "ip_address": "127.0.0.1",
        "hostname": "localhost"
    }
    response = await auth_client.post("/api/v1/agents/register", json=payload)
    assert response.status_code == 201
    data = response.json()
    assert data["status"] == "ACTIVE"

    # Test individual ping endpoint
    ping_resp = await auth_client.post(f"/api/v1/agents/{data['id']}/ping")
    assert ping_resp.status_code == 200
    assert ping_resp.json()["status"] == "ACTIVE"

    # Test ping-all endpoint
    all_resp = await auth_client.post("/api/v1/agents/ping-all")
    assert all_resp.status_code == 200
    assert "total" in all_resp.json()


@pytest.mark.asyncio
async def test_agent_heartbeat_with_valid_key(auth_client: AsyncClient, client: AsyncClient):
    """Verifies that an agent with a valid API key can send heartbeats and receive status."""
    # 1. Register agent
    reg_resp = await auth_client.post("/api/v1/agents/register", json={
        "name": "target-sensor-01",
        "ip_address": "192.0.2.51"
    })
    api_key = reg_resp.json()["api_key"]

    # 2. Send heartbeat
    hb_resp = await client.post(
        "/api/v1/agent/heartbeat",
        headers={"X-Agent-Key": api_key},
        json={"system_info": {"uptime_seconds": 3600, "firewall": "active"}}
    )
    assert hb_resp.status_code == 200
    hb_data = hb_resp.json()
    assert hb_data["status"] == "OK"
    assert "pending_commands_count" in hb_data


@pytest.mark.asyncio
async def test_agent_endpoints_reject_unauthenticated(client: AsyncClient):
    """Verifies that agent endpoints reject requests without a valid X-Agent-Key."""
    # Missing header
    resp1 = await client.post("/api/v1/agent/heartbeat", json={})
    assert resp1.status_code == 401

    # Invalid header
    resp2 = await client.post(
        "/api/v1/agent/heartbeat",
        headers={"X-Agent-Key": "ipds_agent_invalid_secret_key"},
        json={}
    )
    assert resp2.status_code == 401


@pytest.mark.asyncio
async def test_deactivated_agent_rejected(auth_client: AsyncClient, client: AsyncClient):
    """Verifies that deactivating an agent immediately blocks subsequent requests."""
    # 1. Register
    reg_resp = await auth_client.post("/api/v1/agents/register", json={
        "name": "temp-agent",
        "ip_address": "192.0.2.52"
    })
    agent_id = reg_resp.json()["id"]
    api_key = reg_resp.json()["api_key"]

    # 2. Heartbeat succeeds
    hb1 = await client.post("/api/v1/agent/heartbeat", headers={"X-Agent-Key": api_key}, json={})
    assert hb1.status_code == 200

    # 3. Deactivate
    del_resp = await auth_client.delete(f"/api/v1/agents/{agent_id}")
    assert del_resp.status_code == 200
    assert del_resp.json()["is_active"] is False

    # 4. Heartbeat now fails
    hb2 = await client.post("/api/v1/agent/heartbeat", headers={"X-Agent-Key": api_key}, json={})
    assert hb2.status_code == 401
