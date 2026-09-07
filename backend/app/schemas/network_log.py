"""Pydantic schemas for network traffic ingestion and database log responses.
"""

from datetime import datetime
from typing import Optional, Dict, Any
from pydantic import BaseModel, Field, field_validator
from app.core.security import validate_ip_address
from app.schemas.common import ProtocolType


class NetworkTrafficInput(BaseModel):
    """Schema representing incoming network packet/flow log for inspection."""

    source_ip: str = Field(..., description="Source IPv4 or IPv6 address", examples=["192.168.1.105"])
    destination_ip: str = Field(..., description="Destination IPv4 or IPv6 address", examples=["10.0.0.1"])
    source_port: int = Field(..., ge=0, le=65535, description="Source port number", examples=[49152])
    destination_port: int = Field(..., ge=0, le=65535, description="Destination port number", examples=[80])
    protocol: ProtocolType = Field(default=ProtocolType.TCP, description="Transport protocol")

    # Flow Characteristics
    flow_duration: float = Field(default=0.0, ge=0.0, description="Duration of network flow in seconds")
    packet_count: int = Field(default=1, ge=1, description="Number of packets in flow")
    byte_count: int = Field(default=0, ge=0, description="Total bytes transferred in flow")
    tcp_flags: Optional[str] = Field(default=None, description="TCP flags summary e.g. SYN, ACK, FIN, RST")

    # Flow feature metrics (common in datasets like CIC-IDS2017 / NSL-KDD)
    src_to_dst_bytes: Optional[int] = Field(default=0, ge=0)
    dst_to_src_bytes: Optional[int] = Field(default=0, ge=0)
    packet_rate: Optional[float] = Field(default=0.0, ge=0.0, description="Packets per second")
    byte_rate: Optional[float] = Field(default=0.0, ge=0.0, description="Bytes per second")

    # Arbitrary additional feature metrics
    extra_features: Optional[Dict[str, Any]] = Field(default=None, description="Additional custom flow features")

    @field_validator("source_ip", "destination_ip")
    @classmethod
    def validate_ip(cls, value: str) -> str:
        cleaned = value.strip()
        if not validate_ip_address(cleaned):
            raise ValueError(f"'{value}' is not a valid IPv4 or IPv6 address.")
        return cleaned


class NetworkLogResponse(BaseModel):
    """Schema for stored network traffic log returned from the database."""
    id: int
    source_ip: str
    destination_ip: str
    source_port: int
    destination_port: int
    protocol: str
    flow_duration: float
    packet_count: int
    byte_count: int
    tcp_flags: Optional[str]
    prediction: str
    confidence: float
    is_attack: bool
    created_at: datetime

    model_config = {"from_attributes": True}
