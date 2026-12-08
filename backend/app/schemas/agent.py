"""Pydantic schemas for IPDS Agent registration, telemetry, and command dispatch.
"""

from datetime import datetime, timezone
from typing import Optional, List, Dict, Any, Union
from pydantic import BaseModel, Field
from app.schemas.common import AgentStatus, CommandStatus, CommandAction
from app.schemas.network_log import NetworkTrafficInput


class AgentRegisterRequest(BaseModel):
    """Payload for enrolling a new Target Server IPDS Agent."""
    name: str = Field(..., min_length=2, max_length=100, description="Friendly name of agent / server")
    ip_address: str = Field(..., description="Target server IP address")
    hostname: Optional[str] = Field(default=None, description="Target server hostname")
    system_info: Optional[Dict[str, Any]] = Field(default=None, description="Initial system specs (OS, kernel, iptables)")


class AgentRegisterResponse(BaseModel):
    """Credentials and profile returned once upon agent enrollment."""
    id: int
    agent_uuid: str
    name: str
    ip_address: str
    hostname: Optional[str]
    api_key: str = Field(..., description="Secret authentication key. Store safely, never shown again.")
    status: str
    created_at: datetime

    model_config = {"from_attributes": True}


class AgentResponse(BaseModel):
    """Profile and status of a registered IPDS Agent."""
    id: int
    agent_uuid: str
    name: str
    hostname: Optional[str]
    ip_address: str
    status: str
    last_heartbeat: Optional[datetime]
    system_info: Optional[Dict[str, Any]]
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class AgentHeartbeatRequest(BaseModel):
    """Telemetry payload periodically sent by the IPDS Agent."""
    system_info: Optional[Dict[str, Any]] = Field(default=None, description="Updated CPU, memory, or firewall status")


class AgentHeartbeatResponse(BaseModel):
    """Response to agent heartbeat acknowledging health and reporting pending command count."""
    status: str = "OK"
    agent_uuid: str
    pending_commands_count: int = 0
    server_time: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class AgentCommandResponse(BaseModel):
    """Firewall command delivered to the IPDS Agent for execution."""
    id: int
    target_ip: str
    action: str
    rule_command: str
    status: str
    created_at: datetime
    expires_at: Optional[datetime]

    model_config = {"from_attributes": True}


class CommandStatusReportRequest(BaseModel):
    """Report sent by the IPDS Agent following command execution."""
    status: CommandStatus = Field(..., description="Execution outcome (EXECUTED or FAILED)")
    error_message: Optional[str] = Field(default=None, description="Error details if execution failed")


class AgentLogIngestRequest(BaseModel):
    """Single log ingestion payload submitted by the IPDS Agent."""
    log_data: Union[NetworkTrafficInput, Dict[str, Any], str] = Field(
        ...,
        description="Structured flow input or raw syslog / UFW / iptables text line"
    )
    auto_prevent: Optional[bool] = Field(default=None)


class AgentBatchLogIngestRequest(BaseModel):
    """Batch log ingestion payload submitted by the IPDS Agent."""
    logs: List[Union[NetworkTrafficInput, Dict[str, Any], str]] = Field(
        ...,
        min_length=1,
        max_length=500,
        description="List of flow events or raw log strings"
    )
    auto_prevent: Optional[bool] = Field(default=None)
