"""Common Enums and generic schemas used across AI-NIDPS.
"""

from enum import Enum
from typing import Generic, List, TypeVar
from pydantic import BaseModel, Field

T = TypeVar("T")


class DetectionClass(str, Enum):
    """Standardized detection classes required by IPDS pipeline."""
    NORMAL = "NORMAL"
    SCAN = "SCAN"
    DOS = "DOS"


class AttackType(str, Enum):
    """Supported attack categories for Version 1."""
    BENIGN = "BENIGN"
    DOS = "DoS"
    PORT_SCAN = "PortScan"
    NORMAL = "NORMAL"
    SCAN = "SCAN"


class AgentStatus(str, Enum):
    """Lifecycle status of Target Server IPDS Agents."""
    ACTIVE = "ACTIVE"
    INACTIVE = "INACTIVE"
    DISCONNECTED = "DISCONNECTED"


class CommandStatus(str, Enum):
    """Prevention command lifecycle status."""
    PENDING = "PENDING"
    SENT = "SENT"
    EXECUTED = "EXECUTED"
    FAILED = "FAILED"
    EXPIRED = "EXPIRED"


class CommandAction(str, Enum):
    """Firewall actions."""
    BLOCK = "BLOCK"
    UNBLOCK = "UNBLOCK"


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
