"""Tests for Network Intrusion Detection endpoints and pipeline.
"""

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_detect_benign_traffic(client: AsyncClient):
    """Verifies that standard, normal network traffic is classified as BENIGN."""
    payload = {
        "traffic_data": {
            "source_ip": "192.168.1.15",
            "destination_ip": "10.0.0.1",
            "source_port": 52140,
            "destination_port": 443,
            "protocol": "TCP",
            "flow_duration": 4.5,
            "packet_count": 12,
            "byte_count": 3400,
            "tcp_flags": "ACK",
            "packet_rate": 2.6,
            "byte_rate": 755.5
        }
    }

    response = await client.post("/api/v1/detection/analyze", json=payload)
    assert response.status_code == 200
    data = response.json()

    assert data["prediction"] == "BENIGN"
    assert data["is_attack"] is False
    assert data["action_taken"] == "NONE"
    assert data["alert_id"] is None
    assert data["blocked_id"] is None


@pytest.mark.asyncio
async def test_detect_dos_attack_triggers_prevention(client: AsyncClient):
    """Verifies that high-volume DoS patterns trigger detection and automated IP blocking."""
    payload = {
        "traffic_data": {
            "source_ip": "198.51.100.22",
            "destination_ip": "10.0.0.1",
            "source_port": 40123,
            "destination_port": 80,
            "protocol": "TCP",
            "flow_duration": 0.5,
            "packet_count": 3500,
            "byte_count": 280000,
            "tcp_flags": "SYN",
            "packet_rate": 7000.0,
            "byte_rate": 560000.0
        },
        "auto_prevent": True
    }

    response = await client.post("/api/v1/detection/analyze", json=payload)
    assert response.status_code == 200
    data = response.json()

    assert data["prediction"] == "DoS"
    assert data["is_attack"] is True
    assert data["confidence"] >= 0.75
    assert data["action_taken"] == "BLOCKED"
    assert data["alert_id"] is not None
    assert data["blocked_id"] is not None


@pytest.mark.asyncio
async def test_detect_portscan_attack(client: AsyncClient):
    """Verifies that single-packet SYN reconnaissance is classified as PortScan."""
    payload = {
        "traffic_data": {
            "source_ip": "203.0.113.88",
            "destination_ip": "10.0.0.1",
            "source_port": 61234,
            "destination_port": 22,
            "protocol": "TCP",
            "flow_duration": 0.05,
            "packet_count": 1,
            "byte_count": 40,
            "tcp_flags": "SYN",
            "packet_rate": 20.0,
            "byte_rate": 800.0
        }
    }

    response = await client.post("/api/v1/detection/analyze", json=payload)
    assert response.status_code == 200
    data = response.json()

    assert data["prediction"] == "PortScan"
    assert data["is_attack"] is True
    assert data["action_taken"] in ["BLOCKED", "ALERT_ONLY"]


@pytest.mark.asyncio
async def test_batch_detection(client: AsyncClient):
    """Verifies processing a batch of multiple network flow records."""
    payload = {
        "events": [
            {
                "source_ip": "192.168.1.100",
                "destination_ip": "10.0.0.1",
                "source_port": 50000,
                "destination_port": 80,
                "protocol": "TCP",
                "flow_duration": 2.0,
                "packet_count": 10,
                "byte_count": 1500,
                "tcp_flags": "ACK"
            },
            {
                "source_ip": "198.51.100.99",
                "destination_ip": "10.0.0.1",
                "source_port": 50001,
                "destination_port": 80,
                "protocol": "TCP",
                "flow_duration": 0.1,
                "packet_count": 4000,
                "byte_count": 300000,
                "tcp_flags": "SYN",
                "packet_rate": 40000.0
            }
        ]
    }

    response = await client.post("/api/v1/detection/batch", json=payload)
    assert response.status_code == 200
    data = response.json()

    assert data["total_processed"] == 2
    assert data["attacks_detected"] >= 1
    assert data["benign_count"] >= 1
    assert len(data["results"]) == 2


@pytest.mark.asyncio
async def test_network_logs_endpoint_requires_auth(client: AsyncClient):
    """Verifies that viewing network audit logs requires Sysadmin authentication."""
    response = await client.get("/api/v1/detection/logs")
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_network_logs_accessible_with_sysadmin_auth(auth_client: AsyncClient):
    """Verifies that viewing network audit logs succeeds with Sysadmin JWT token."""
    response = await auth_client.get("/api/v1/detection/logs")
    assert response.status_code == 200
    data = response.json()
    assert "items" in data
    assert "total" in data
