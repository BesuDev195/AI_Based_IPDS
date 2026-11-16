"""Tests for Pydantic input validation and security constraints.
"""

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_invalid_ip_rejected(client: AsyncClient):
    """Verifies that malformed IP strings are rejected with HTTP 422."""
    payload = {
        "traffic_data": {
            "source_ip": "not-an-ip-address",
            "destination_ip": "10.0.0.1",
            "source_port": 80,
            "destination_port": 80
        }
    }
    response = await client.post("/api/v1/detection/analyze", json=payload)
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_invalid_port_range_rejected(client: AsyncClient):
    """Verifies that port numbers outside 0-65535 are rejected."""
    payload = {
        "traffic_data": {
            "source_ip": "192.168.1.1",
            "destination_ip": "10.0.0.1",
            "source_port": -1,
            "destination_port": 70000
        }
    }
    response = await client.post("/api/v1/detection/analyze", json=payload)
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_invalid_prevention_block_payload(auth_client: AsyncClient):
    """Verifies that invalid IP addresses in block requests are rejected by schema validation."""
    payload = {
        "ip_address": "999.999.999.999",
        "reason": "Test"
    }
    response = await auth_client.post("/api/v1/prevention/block", json=payload)
    assert response.status_code == 422
