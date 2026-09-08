"""Tests for Traffic and Attack Simulation endpoints.
"""

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_simulation_sample_previews(auth_client: AsyncClient):
    """Verifies that sample synthetic payloads can be previewed."""
    for event_type in ["NORMAL", "SCAN", "DOS"]:
        resp = await auth_client.get(f"/api/v1/simulation/sample/{event_type}")
        assert resp.status_code == 200
        data = resp.json()
        assert "source_ip" in data
        assert "destination_ip" in data
        assert "protocol" in data


@pytest.mark.asyncio
async def test_simulation_pipeline_execution(auth_client: AsyncClient):
    """Verifies that triggering simulation processes events through the entire pipeline."""
    payload = {
        "event_type": "SCAN",
        "count": 2,
        "auto_prevent": False
    }
    resp = await auth_client.post("/api/v1/simulation/generate", json=payload)
    assert resp.status_code == 200
    results = resp.json()
    assert len(results) == 2
    for r in results:
        assert r["is_attack"] is True
        assert r["standard_class"] == "SCAN"
        assert r["action_taken"] == "ALERT_ONLY"
