"""Tests for Frontend-Compatible Dashboard APIs.
"""

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_dashboard_stats_summary_extended(auth_client: AsyncClient):
    """Verifies that stats summary endpoint returns all required metrics."""
    resp = await auth_client.get("/api/v1/stats/summary")
    assert resp.status_code == 200
    data = resp.json()

    # Core contracts
    assert "network_traffic" in data
    assert "attack_breakdown" in data
    assert "prevention_stats" in data
    assert "agent_stats" in data

    # Sub-fields
    assert "total_events_analyzed" in data["network_traffic"]
    assert "active_blocked_ips" in data["prevention_stats"]
    assert "pending_commands" in data["prevention_stats"]
    assert "total_agents" in data["agent_stats"]


@pytest.mark.asyncio
async def test_dashboard_agents_list(auth_client: AsyncClient):
    """Verifies that listing agents returns paginated response."""
    resp = await auth_client.get("/api/v1/agents")
    assert resp.status_code == 200
    data = resp.json()
    assert "items" in data
    assert "total" in data
    assert "page" in data


@pytest.mark.asyncio
async def test_dashboard_prevention_commands_list(auth_client: AsyncClient):
    """Verifies that listing prevention commands returns paginated response."""
    resp = await auth_client.get("/api/v1/prevention/commands")
    assert resp.status_code == 200
    data = resp.json()
    assert "items" in data
    assert "total" in data
