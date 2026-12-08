"""Tests for ICMP Ping and Device Reachability Utility.
"""

import pytest
import asyncio
from unittest.mock import patch
from app.core.ping import ping_host, _sync_icmp_socket_ping


@pytest.mark.asyncio
async def test_ping_host_reachable_loopback():
    """Verifies that localhost loopback is reachable."""
    is_up = await ping_host("127.0.0.1", timeout_seconds=1.0)
    assert is_up is True


@pytest.mark.asyncio
async def test_ping_host_unreachable_doc_ip():
    """Verifies that TEST-NET documentation IP (192.0.2.1) correctly times out as unreachable."""
    is_up = await ping_host("192.0.2.1", timeout_seconds=0.4)
    assert is_up is False


@pytest.mark.asyncio
async def test_ping_host_empty_or_invalid():
    """Verifies invalid targets are rejected safely without exception."""
    assert await ping_host("") is False
    assert await ping_host("   ") is False
    assert await ping_host("invalid; rm -rf /") is False


@pytest.mark.asyncio
async def test_ping_host_without_system_ping_binary():
    """Simulates a Docker container where /bin/ping executable is NOT installed.
    
    Verifies that ping_host successfully falls back to pure Python ICMP sockets.
    """
    with patch("shutil.which", return_value=None):
        is_up = await ping_host("127.0.0.1", timeout_seconds=1.0)
        assert is_up is True


@pytest.mark.asyncio
async def test_ping_host_with_icmp_blocked_tcp_fallback():
    """Simulates a Docker or cloud firewall environment where ICMP is blocked,
    and verifies that active TCP probe detects that the target device is online.
    """
    with patch("shutil.which", return_value=None), \
         patch("app.core.ping._sync_icmp_socket_ping", return_value=False):
        # 127.0.0.1 has listening or active RST ports
        is_up = await ping_host("127.0.0.1", timeout_seconds=0.5)
        assert is_up is True
