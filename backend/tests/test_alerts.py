"""Tests for Security Alerts and Dashboard Stats endpoints with Sysadmin authentication.
"""

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_alerts_endpoint_requires_sysadmin_auth(client: AsyncClient):
    """Verifies that unauthenticated requests to /alerts return 401 Unauthorized."""
    response = await client.get("/api/v1/alerts")
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_alerts_accessible_by_sysadmin(auth_client: AsyncClient):
    """Verifies that an authenticated Sysadmin can list alerts."""
    response = await auth_client.get("/api/v1/alerts")
    assert response.status_code == 200
    data = response.json()
    assert "items" in data
    assert "total" in data


@pytest.mark.asyncio
async def test_stats_summary_requires_sysadmin_auth(client: AsyncClient):
    """Verifies that accessing /stats/summary without authentication returns 401."""
    response = await client.get("/api/v1/stats/summary")
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_stats_summary_accessible_by_sysadmin(auth_client: AsyncClient):
    """Verifies that an authenticated Sysadmin can view dashboard statistics."""
    response = await auth_client.get("/api/v1/stats/summary")
    assert response.status_code == 200
    data = response.json()
    assert "network_traffic" in data
    assert "attack_breakdown" in data
    assert "prevention_stats" in data
