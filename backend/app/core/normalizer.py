"""Log Normalization Engine for AI-NIDPS.

Converts diverse incoming formats (JSON flow records, syslog lines, UFW logs,
iptables logs) into a standardized NormalizedEvent structure.
"""

import re
from datetime import datetime, timezone
from typing import Optional, Dict, Any, Union
from pydantic import BaseModel, Field
from app.core.logging import logger
from app.core.security import validate_ip_address
from app.schemas.network_log import NetworkTrafficInput
from app.schemas.common import ProtocolType


class NormalizedEvent(BaseModel):
    """Standardized internal representation of any network security event."""
    source_ip: str
    destination_ip: str
    source_port: int = Field(default=0, ge=0, le=65535)
    destination_port: int = Field(default=0, ge=0, le=65535)
    protocol: str = Field(default="TCP")
    flow_duration: float = Field(default=0.0, ge=0.0)
    packet_count: int = Field(default=1, ge=1)
    byte_count: int = Field(default=0, ge=0)
    tcp_flags: Optional[str] = None
    packet_rate: float = Field(default=0.0, ge=0.0)
    byte_rate: float = Field(default=0.0, ge=0.0)
    raw_log: Optional[str] = None
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    extra_data: Dict[str, Any] = Field(default_factory=dict)


class MalformedLogError(ValueError):
    """Raised when incoming raw log cannot be parsed into a minimal valid event."""
    pass


class LogNormalizer:
    """Parser and normalizer for heterogeneous firewall and network logs."""

    # Regex patterns for key-value pair logs common in Linux/iptables/UFW
    _RE_SRC = re.compile(r'\bSRC=([^\s]+)', re.IGNORECASE)
    _RE_DST = re.compile(r'\bDST=([^\s]+)', re.IGNORECASE)
    _RE_SPT = re.compile(r'\bSPT=(\d+)', re.IGNORECASE)
    _RE_DPT = re.compile(r'\bDPT=(\d+)', re.IGNORECASE)
    _RE_PROTO = re.compile(r'\bPROTO=([^\s]+)', re.IGNORECASE)
    _RE_LEN = re.compile(r'\bLEN=(\d+)', re.IGNORECASE)
    _RE_FLAGS = re.compile(r'\b(SYN|ACK|FIN|RST|PSH|URG)\b', re.IGNORECASE)

    @classmethod
    def normalize(cls, raw_input: Union[str, Dict[str, Any], NetworkTrafficInput]) -> NormalizedEvent:
        """Normalizes any supported input format into a NormalizedEvent."""
        if isinstance(raw_input, NetworkTrafficInput):
            return cls._from_traffic_input(raw_input)
        elif isinstance(raw_input, dict):
            return cls._from_dict(raw_input)
        elif isinstance(raw_input, str):
            return cls._from_string(raw_input)
        else:
            raise MalformedLogError(f"Unsupported log input type: {type(raw_input)}")

    @classmethod
    def _from_traffic_input(cls, item: NetworkTrafficInput) -> NormalizedEvent:
        duration = max(item.flow_duration, 0.0001)
        pkt_rate = item.packet_rate if (item.packet_rate and item.packet_rate > 0) else (item.packet_count / duration)
        byte_rate = item.byte_rate if (item.byte_rate and item.byte_rate > 0) else (item.byte_count / duration)

        proto_str = item.protocol.value if hasattr(item.protocol, "value") else str(item.protocol).upper()

        return NormalizedEvent(
            source_ip=item.source_ip,
            destination_ip=item.destination_ip,
            source_port=item.source_port,
            destination_port=item.destination_port,
            protocol=proto_str,
            flow_duration=item.flow_duration,
            packet_count=item.packet_count,
            byte_count=item.byte_count,
            tcp_flags=item.tcp_flags,
            packet_rate=pkt_rate,
            byte_rate=byte_rate,
            extra_data=item.extra_features or {}
        )

    @classmethod
    def _from_dict(cls, data: Dict[str, Any]) -> NormalizedEvent:
        src_ip = str(data.get("source_ip") or data.get("src_ip") or data.get("src") or "").strip()
        dst_ip = str(data.get("destination_ip") or data.get("dst_ip") or data.get("dst") or "127.0.0.1").strip()

        if not src_ip or not validate_ip_address(src_ip):
            raise MalformedLogError(f"Invalid or missing source IP address in dictionary: '{src_ip}'")
        if not validate_ip_address(dst_ip):
            dst_ip = "127.0.0.1"

        src_port = int(data.get("source_port") or data.get("src_port") or data.get("spt") or 0)
        dst_port = int(data.get("destination_port") or data.get("dst_port") or data.get("dpt") or 0)
        protocol = str(data.get("protocol") or data.get("proto") or "TCP").upper()

        duration = float(data.get("flow_duration") or data.get("duration") or 0.0)
        pkt_count = int(data.get("packet_count") or data.get("packets") or 1)
        byte_count = int(data.get("byte_count") or data.get("bytes") or data.get("len") or 0)
        tcp_flags = data.get("tcp_flags") or data.get("flags")

        safe_dur = max(duration, 0.0001)
        pkt_rate = float(data.get("packet_rate") or (pkt_count / safe_dur))
        byte_rate = float(data.get("byte_rate") or (byte_count / safe_dur))

        return NormalizedEvent(
            source_ip=src_ip,
            destination_ip=dst_ip,
            source_port=src_port,
            destination_port=dst_port,
            protocol=protocol,
            flow_duration=duration,
            packet_count=pkt_count,
            byte_count=byte_count,
            tcp_flags=str(tcp_flags) if tcp_flags else None,
            packet_rate=pkt_rate,
            byte_rate=byte_rate,
            raw_log=str(data.get("raw_log") or ""),
            extra_data={k: v for k, v in data.items() if k not in {
                "source_ip", "src_ip", "src", "destination_ip", "dst_ip", "dst",
                "source_port", "src_port", "spt", "destination_port", "dst_port", "dpt",
                "protocol", "proto", "flow_duration", "duration", "packet_count", "packets",
                "byte_count", "bytes", "len", "tcp_flags", "flags", "packet_rate", "byte_rate", "raw_log"
            }}
        )

    @classmethod
    def _from_string(cls, log_line: str) -> NormalizedEvent:
        """Parses Linux syslog, UFW, or iptables raw log string."""
        line = log_line.strip()
        if not line:
            raise MalformedLogError("Log line cannot be empty.")

        src_match = cls._RE_SRC.search(line)
        dst_match = cls._RE_DST.search(line)

        if not src_match:
            raise MalformedLogError(f"Could not extract source IP from log line: '{line}'")

        src_ip = src_match.group(1).strip()
        if not validate_ip_address(src_ip):
            raise MalformedLogError(f"Extracted source IP '{src_ip}' is not a valid IP address.")

        dst_ip = dst_match.group(1).strip() if dst_match else "127.0.0.1"
        if not validate_ip_address(dst_ip):
            dst_ip = "127.0.0.1"

        spt_match = cls._RE_SPT.search(line)
        dpt_match = cls._RE_DPT.search(line)
        proto_match = cls._RE_PROTO.search(line)
        len_match = cls._RE_LEN.search(line)

        src_port = int(spt_match.group(1)) if spt_match else 0
        dst_port = int(dpt_match.group(1)) if dpt_match else 0
        protocol = proto_match.group(1).upper() if proto_match else "TCP"
        byte_count = int(len_match.group(1)) if len_match else 60

        flags = " ".join(cls._RE_FLAGS.findall(line)).upper() or None

        return NormalizedEvent(
            source_ip=src_ip,
            destination_ip=dst_ip,
            source_port=src_port,
            destination_port=dst_port,
            protocol=protocol,
            flow_duration=0.1,
            packet_count=1,
            byte_count=byte_count,
            tcp_flags=flags,
            packet_rate=10.0,
            byte_rate=float(byte_count * 10),
            raw_log=line
        )
