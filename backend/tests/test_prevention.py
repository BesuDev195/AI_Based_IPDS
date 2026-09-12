"""Tests for Intrusion Prevention, IP Blocking, and Firewall Rule endpoints.
"""

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_prevention_endpoints_require_authentication(client: AsyncClient):
    """Verifies that prevention endpoints reject unauthenticated requests with 401."""
    response = await client.get("/api/v1/prevention/blocked-ips")
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_manual_block_and_unblock_cycle(auth_client: AsyncClient):
    """Tests manual IP block, listing, rule inspection, and subsequent unblock using sysadmin auth."""
    test_ip = "198.51.100.77"

    # 1. Block the IP
    block_payload = {
        "ip_address": test_ip,
        "reason": "Test manual block",
        "attack_type": "DoS",
        "duration_minutes": 30
    }
    block_resp = await auth_client.post("/api/v1/prevention/block", json=block_payload)
    assert block_resp.status_code == 201
    block_data = block_resp.json()
    assert block_data["ip_address"] == test_ip
    assert block_data["is_active"] is True
    assert "iptables" in block_data["generated_rule"]

    # 2. Verify IP appears in blocked list
    list_resp = await auth_client.get("/api/v1/prevention/blocked-ips?is_active=true")
    assert list_resp.status_code == 200
    list_data = list_resp.json()
    assert any(item["ip_address"] == test_ip for item in list_data["items"])

    # 3. Inspect generated firewall rule
    rule_resp = await auth_client.get(f"/api/v1/prevention/rules/{test_ip}")
    assert rule_resp.status_code == 200
    rule_data = rule_resp.json()
    assert test_ip in rule_data["rule_command"]
    assert rule_data["action"] == "DROP"

    # 4. Unblock the IP
    unblock_payload = {
        "ip_address": test_ip,
        "reason": "Testing complete"
    }
    unblock_resp = await auth_client.post("/api/v1/prevention/unblock", json=unblock_payload)
    assert unblock_resp.status_code == 200
    unblock_data = unblock_resp.json()
    assert unblock_data["is_active"] is False
    assert unblock_data["unblocked_at"] is not None


@pytest.mark.asyncio
async def test_unblock_nonexistent_ip_returns_404(auth_client: AsyncClient):
    """Verifies that attempting to unblock an unknown IP returns 404."""
    response = await auth_client.post(
        "/api/v1/prevention/unblock",
        json={"ip_address": "192.0.2.1", "reason": "Not in list"}
    )
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_block_ip_injection_payload_rejected(auth_client: AsyncClient):
    """Verifies that SQL/command injection payloads in IP address are rejected."""
    bad_ips = [
        "198.51.100.1; DROP TABLE users; --",
        "10.0.0.1 && cat /etc/passwd",
        "10.0.0.1' OR '1'='1",
        "invalid-ip-string",
    ]
    for bad_ip in bad_ips:
        resp = await auth_client.post(
            "/api/v1/prevention/block",
            json={"ip_address": bad_ip, "reason": "Attack"}
        )
        assert resp.status_code == 422

