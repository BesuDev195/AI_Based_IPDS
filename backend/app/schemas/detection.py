"""Pydantic schemas for ML detection analysis requests and prediction responses.
"""

from datetime import datetime, timezone
from typing import List, Dict, Optional
from pydantic import BaseModel, Field
from datetime import datetime, timezone
from typing import List, Dict, Optional
from pydantic import BaseModel, Field
from app.schemas.common import AttackType, DetectionClass, ActionTaken, SeverityLevel
from app.schemas.network_log import NetworkTrafficInput


class DetectionRequest(BaseModel):
    """Payload for submitting a single network event for intrusion analysis."""
    traffic_data: NetworkTrafficInput
    auto_prevent: Optional[bool] = Field(
        default=None,
        description="Override global auto-prevention setting for this event"
    )


class DetectionResponse(BaseModel):
    """Comprehensive result returned after ML analysis and prevention evaluation."""
    log_id: int
    source_ip: str
    destination_ip: str
    prediction: AttackType
    standard_class: Optional[DetectionClass] = None
    is_attack: bool
    confidence: float
    probabilities: Dict[str, float] = Field(default_factory=dict)
    severity: Optional[SeverityLevel] = None
    action_taken: ActionTaken
    alert_id: Optional[int] = None
    blocked_id: Optional[int] = None
    command_id: Optional[int] = None
    agent_id: Optional[int] = None
    reason: Optional[str] = None
    model_version: Optional[str] = None
    message: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class BatchDetectionRequest(BaseModel):
    """Payload for submitting multiple network flow records for batch analysis."""
    events: List[NetworkTrafficInput] = Field(..., min_length=1, max_length=500)
    auto_prevent: Optional[bool] = Field(default=None)


class BatchDetectionResponse(BaseModel):
    """Summary and itemized results for a batch detection request."""
    total_processed: int
    attacks_detected: int
    benign_count: int
    actions_taken: Dict[str, int]
    results: List[DetectionResponse]
