"""Common Enums and generic schemas used across AI-NIDPS.
"""

from enum import Enum
from typing import Generic, List, TypeVar
from pydantic import BaseModel, Field

T = TypeVar("T")


class AttackType(str, Enum):
    """Supported attack categories for Version 1."""
    BENIGN = "BENIGN"
    DOS = "DoS"
    PORT_SCAN = "PortScan"


class SeverityLevel(str, Enum):
    """Alert severity rating."""
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class ActionTaken(str, Enum):
    """Prevention actions executed upon detection."""
    NONE = "NONE"
    ALERT_ONLY = "ALERT_ONLY"
    BLOCKED = "BLOCKED"


class FirewallBackend(str, Enum):
    """Supported firewall prevention adapters."""
    SIMULATION = "simulation"
    IPTABLES = "iptables"
    NFTABLES = "nftables"


class ProtocolType(str, Enum):
    """Supported network transport protocols."""
    TCP = "TCP"
    UDP = "UDP"
    ICMP = "ICMP"
    OTHER = "OTHER"


class PaginatedResponse(BaseModel, Generic[T]):
    """Standard paginated API response container."""
    items: List[T]
    total: int
    page: int
    page_size: int
    total_pages: int
