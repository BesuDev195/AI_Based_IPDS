"""ICMP Ping and Device Reachability Utility for Agent Availability Verification.

Features multi-tiered reachability verification:
1. Pure Python ICMP Socket Ping (Linux unprivileged SOCK_DGRAM ICMP & SOCK_RAW)
   - Works in Docker containers without requiring external ping binaries.
2. System Ping Binary Subprocess (Linux iputils/busybox, macOS, Windows)
   - Cross-platform argument handling (-c/-n, -W/-w).
3. TCP Reachability Probe (SYN / RST) Fallback
   - Detects if host is actively responding when ICMP is blocked by container NAT/firewalls.
"""

import asyncio
import ipaddress
import os
import platform
import re
import select
import shutil
import socket
import struct
from typing import Tuple, Optional
from app.core.logging import logger

HOSTNAME_REGEX = re.compile(r"^[a-zA-Z0-9.-]{1,253}$")
COMMON_PROBE_PORTS = (22, 80, 443, 8000, 8080, 3389)


def _icmp_checksum(data: bytes) -> int:
    """Calculates internet checksum for ICMP packets."""
    if len(data) % 2:
        data += b"\x00"
    csum = 0
    for i in range(0, len(data), 2):
        csum += (data[i] << 8) + data[i + 1]
    csum = (csum >> 16) + (csum & 0xFFFF)
    csum += (csum >> 16)
    return ~csum & 0xFFFF


def _sync_icmp_socket_ping(target_ip: str, timeout: float = 1.0) -> bool:
    """Sends an ICMP Echo Request using pure Python sockets.
    
    Tries Linux unprivileged ICMP socket (SOCK_DGRAM) first, which works in Docker
    without root or CAP_NET_RAW. Falls back to raw socket (SOCK_RAW) if permitted.
    """
    # 1. Unprivileged ICMP Datagram Socket (Linux kernel 3.0+ ping_group_range)
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_ICMP)
        sock.settimeout(timeout)
        # Type 8 (Echo Request), Code 0, Checksum 0, ID 0, Sequence 1
        packet = struct.pack("!BBHHH", 8, 0, 0, 0, 1) + b"AI_NIDPS_ECHO"
        sock.sendto(packet, (target_ip, 1))
        readable, _, _ = select.select([sock], [], [], timeout)
        if readable:
            data, _ = sock.recvfrom(1024)
            sock.close()
            # In SOCK_DGRAM, byte 0 is the ICMP type. Type 0 is Echo Reply
            return len(data) > 0 and data[0] == 0
        sock.close()
    except Exception as exc:
        logger.debug(f"[Ping Socket] SOCK_DGRAM error for {target_ip}: {exc}")
        # 2. Raw ICMP Socket (when running as root or with CAP_NET_RAW)
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_RAW, socket.IPPROTO_ICMP)
            sock.settimeout(timeout)
            pkt_id = os.getpid() & 0xFFFF
            header = struct.pack("!BBHHH", 8, 0, 0, pkt_id, 1)
            payload = b"AI_NIDPS_ECHO"
            csum = _icmp_checksum(header + payload)
            packet = struct.pack("!BBHHH", 8, 0, csum, pkt_id, 1) + payload
            sock.sendto(packet, (target_ip, 1))
            readable, _, _ = select.select([sock], [], [], timeout)
            if readable:
                data, _ = sock.recvfrom(1024)
                sock.close()
                # IP header is typically 20 bytes for IPv4 RAW
                if len(data) >= 28:
                    icmp_type = data[20]
                    return icmp_type == 0
            sock.close()
        except Exception as raw_exc:
            logger.debug(f"[Ping Socket] SOCK_RAW error for {target_ip}: {raw_exc}")

    return False


async def _probe_tcp_ports(host: str, ports: Tuple[int, ...] = COMMON_PROBE_PORTS, timeout: float = 0.5) -> bool:
    """Probes common TCP ports to detect if a device is online.
    
    A successful connection OR an explicit TCP RST (ConnectionRefusedError) proves
    that the target host is powered on and active on the network.
    """
    async def _probe_single(port: int) -> bool:
        try:
            fut = asyncio.open_connection(host, port)
            reader, writer = await asyncio.wait_for(fut, timeout=timeout)
            writer.close()
            await writer.wait_closed()
            return True
        except ConnectionRefusedError:
            # TCP RST returned from target machine -> target is definitely ONLINE
            return True
        except Exception:
            return False

    tasks = [_probe_single(p) for p in ports]
    results = await asyncio.gather(*tasks)
    return any(results)


async def _system_ping(clean_target: str, timeout_seconds: float) -> Tuple[bool, Optional[str]]:
    """Runs the operating system's ping binary if installed."""
    ping_bin = shutil.which("ping")
    if not ping_bin:
        return False, "ping binary not installed in container/system"

    timeout_int = max(1, int(timeout_seconds))
    system_os = platform.system().lower()

    if system_os == "windows":
        cmd = [ping_bin, "-n", "1", "-w", str(timeout_int * 1000), clean_target]
    elif system_os == "darwin":
        cmd = [ping_bin, "-c", "1", "-t", str(timeout_int), clean_target]
    else:
        # Standard Linux iputils-ping
        cmd = [ping_bin, "-c", "1", "-W", str(timeout_int), clean_target]

    try:
        proc = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )
        stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=timeout_seconds + 1.5)
        if proc.returncode == 0:
            return True, None

        # Check if -W is unsupported (e.g. Alpine BusyBox), retry with -w
        stderr_str = stderr.decode("utf-8", errors="ignore")
        if "invalid" in stderr_str.lower() and system_os == "linux":
            proc2 = await asyncio.create_subprocess_exec(
                ping_bin, "-c", "1", "-w", str(timeout_int), clean_target,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            stdout2, stderr2 = await asyncio.wait_for(proc2.communicate(), timeout=timeout_seconds + 1.5)
            if proc2.returncode == 0:
                return True, None
            return False, stderr2.decode("utf-8", errors="ignore").strip()

        return False, stderr_str.strip() or f"exit code {proc.returncode}"
    except asyncio.TimeoutError:
        try:
            proc.kill()
        except ProcessLookupError:
            pass
        return False, "timeout"
    except Exception as exc:
        return False, str(exc)


async def ping_host(target: str, timeout_seconds: float = 1.0) -> bool:
    """Checks reachability of an IP address or hostname using multi-tiered verification.
    
    Execution sequence:
    1. Pure Python ICMP Socket (works in Docker without ping utility)
    2. OS Ping Binary Subprocess (if ping is installed)
    3. TCP Probe (SYN/RST on common ports if ICMP is blocked by container NAT/firewall)
    
    Args:
        target: IP address (IPv4/IPv6) or valid hostname.
        timeout_seconds: Timeout in seconds for the reachability check.
        
    Returns:
        bool: True if target responds to ICMP echo or active TCP response, False otherwise.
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

    # 1. Pure Python ICMP Socket Ping (Docker unprivileged ICMP)
    try:
        socket_reachable = await asyncio.to_thread(_sync_icmp_socket_ping, clean_target, timeout_seconds)
        if socket_reachable:
            logger.info(f"[Ping] Host {clean_target} is reachable via Python ICMP socket.")
            return True
    except Exception as e:
        logger.debug(f"[Ping] Socket ICMP failed for {clean_target}: {e}")

    # 2. System Ping Binary (iputils-ping, busybox, etc.)
    sys_reachable, err_detail = await _system_ping(clean_target, timeout_seconds)
    if sys_reachable:
        logger.info(f"[Ping] Host {clean_target} is reachable via system ping.")
        return True

    # 3. TCP Reachability Probe (fallback for Docker bridge NAT / ICMP-filtered environments)
    try:
        tcp_timeout = min(timeout_seconds, 1.0)
        tcp_reachable = await _probe_tcp_ports(clean_target, timeout=tcp_timeout)
        if tcp_reachable:
            logger.info(f"[Ping] Host {clean_target} is reachable via TCP port probe (active SYN/RST response).")
            return True
    except Exception as e:
        logger.debug(f"[Ping] TCP probe failed for {clean_target}: {e}")

    logger.warning(
        f"[Ping] Host {clean_target} unreachable via ICMP and TCP probe. "
        f"(System ping note: {err_detail or 'N/A'})"
    )
    return False
