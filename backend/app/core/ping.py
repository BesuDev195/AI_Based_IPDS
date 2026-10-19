"""ICMP Ping Utility for Agent Device Availability Verification.
"""

import asyncio
import ipaddress
import re
from typing import Optional
from app.core.logging import logger

HOSTNAME_REGEX = re.compile(r"^[a-zA-Z0-9.-]{1,253}$")


async def ping_host(target: str, timeout_seconds: float = 1.0) -> bool:
    """Checks reachability of an IP address or hostname using system ping.
    
    Args:
        target: IP address (IPv4/IPv6) or valid hostname.
        timeout_seconds: Timeout in seconds for the ping check (default: 1.0s).
        
    Returns:
        bool: True if target responds to ICMP echo request, False otherwise.
    """
    clean_target = target.strip()
    if not clean_target:
        return False

    # Validate target format to prevent injection attacks
    is_ip = False
    try:
        ipaddress.ip_address(clean_target)
        is_ip = True
    except ValueError:
        pass

    if not is_ip and not HOSTNAME_REGEX.match(clean_target):
        logger.warning(f"[Ping] Invalid target IP/hostname format: {clean_target}")
        return False

    timeout_int = max(1, int(timeout_seconds))

    try:
        # Use -c 1 (1 packet), -W <timeout> (timeout in seconds)
        # On Linux, ping without shell execution is safe
        proc = await asyncio.create_subprocess_exec(
            "ping",
            "-c", "1",
            "-W", str(timeout_int),
            clean_target,
            stdout=asyncio.subprocess.DEVNULL,
            stderr=asyncio.subprocess.DEVNULL
        )
        
        # Add safety deadline
        await asyncio.wait_for(proc.communicate(), timeout=timeout_seconds + 1.0)
        return proc.returncode == 0
    except asyncio.TimeoutError:
        logger.debug(f"[Ping] Timed out pinging {clean_target}")
        try:
            proc.kill()
        except ProcessLookupError:
            pass
        return False
    except Exception as exc:
        logger.debug(f"[Ping] Ping error for {clean_target}: {exc}")
        return False
