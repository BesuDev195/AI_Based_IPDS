"""Pydantic schemas for Incident Alerts.
"""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field
from app.schemas.common import AttackType, SeverityLevel, ActionTaken


class AlertResponse(BaseModel):
    """Schema representing an incident alert returned to clients."""
    id: int
    network_log_id: Optional[int]
    source_ip: str
    destination_ip: str
    attack_type: AttackType
    severity: SeverityLevel
    confidence: float
    action_taken: ActionTaken
    is_resolved: bool
    description: Optional[str]
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class AlertUpdate(BaseModel):
    """Payload to update an alert's status (e.g. resolve or add notes)."""
    is_resolved: Optional[bool] = None
    description: Optional[str] = Field(None, max_length=500)


class AlertFilterParams(BaseModel):
    """Query parameters for filtering alert lists."""
    attack_type: Optional[AttackType] = None
    severity: Optional[SeverityLevel] = None
    is_resolved: Optional[bool] = None
    source_ip: Optional[str] = None
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1, le=100)
