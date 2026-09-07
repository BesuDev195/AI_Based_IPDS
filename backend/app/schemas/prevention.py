"""Pydantic schemas for Intrusion Prevention, IP Blocking, and Firewall Rules.
"""

from datetime import datetime, timezone
from typing import Optional
from pydantic import BaseModel, Field, field_validator
from app.core.security import validate_ip_address
from app.schemas.common import AttackType, FirewallBackend


class BlockIPRequest(BaseModel):
    """Payload to block an IP address manually or programmatically."""
    ip_address: str = Field(..., description="IPv4 or IPv6 address to block", examples=["198.51.100.42"])
    reason: str = Field(..., max_length=255, description="Reason for blocking", examples=["DoS flood detected"])
    attack_type: Optional[AttackType] = Field(default=None, description="Associated attack category")
    duration_minutes: Optional[int] = Field(
        default=60,
        ge=0,
        description="Duration in minutes (0 means indefinite until manually unblocked)"
    )

    @field_validator("ip_address")
    @classmethod
    def validate_ip(cls, value: str) -> str:
        cleaned = value.strip()
        if not validate_ip_address(cleaned):
            raise ValueError(f"'{value}' is not a valid IPv4 or IPv6 address.")
        return cleaned


class UnblockIPRequest(BaseModel):
    """Payload to unblock a previously blocked IP address."""
    ip_address: str = Field(..., description="IPv4 or IPv6 address to unblock")
    reason: Optional[str] = Field(default="Administrative unblock", max_length=255)

    @field_validator("ip_address")
    @classmethod
    def validate_ip(cls, value: str) -> str:
        cleaned = value.strip()
        if not validate_ip_address(cleaned):
            raise ValueError(f"'{value}' is not a valid IPv4 or IPv6 address.")
        return cleaned


class BlockedIPResponse(BaseModel):
    """Schema representing an active or historical blocked IP record."""
    id: int
    ip_address: str
    reason: str
    attack_type: Optional[str]
    firewall_backend: FirewallBackend
    generated_rule: Optional[str]
    auto_blocked: bool
    is_active: bool
    blocked_at: datetime
    expires_at: Optional[datetime]
    unblocked_at: Optional[datetime]
    unblock_reason: Optional[str]

    model_config = {"from_attributes": True}


class FirewallRuleSchema(BaseModel):
    """Structured representation of a generated firewall command/rule."""
    ip_address: str
    action: str = Field(default="DROP", description="Firewall action (DROP, REJECT)")
    backend: FirewallBackend
    rule_command: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
