"""Simulation and synthetic event generation endpoints.

Allows administrators and developers to test the complete detection and prevention
pipeline without needing a connected target server.
"""

from typing import List, Optional
from pydantic import BaseModel, Field
from fastapi import APIRouter, Depends, Query, Path, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.api.deps import get_db, get_current_active_sysadmin, get_detection_service
from app.schemas.detection import DetectionResponse
from app.schemas.network_log import NetworkTrafficInput
from app.services.detection_service import DetectionService
from app.services.simulation_service import SimulationService, simulation_service

router = APIRouter(dependencies=[Depends(get_current_active_sysadmin)])


class SimulationTriggerRequest(BaseModel):
    """Payload to trigger synthetic simulation events."""
    event_type: str = Field(default="NORMAL", description="Type of event: NORMAL, SCAN, or DOS")
    count: int = Field(default=1, ge=1, le=50, description="Number of synthetic events to simulate")
    auto_prevent: Optional[bool] = Field(default=None, description="Override auto-prevention for this run")


@router.post(
    "/generate",
    response_model=List[DetectionResponse],
    summary="Run Synthetic Attack / Traffic Simulation",
    status_code=status.HTTP_200_OK
)
async def trigger_simulation(
    payload: SimulationTriggerRequest,
    db: AsyncSession = Depends(get_db),
    detection_service: DetectionService = Depends(get_detection_service)
) -> List[DetectionResponse]:
    """Generates synthetic network events and executes them through the full pipeline."""
    return await simulation_service.run_simulation(
        session=db,
        event_type=payload.event_type,
        count=payload.count,
        auto_prevent=payload.auto_prevent,
        detection_service=detection_service
    )


@router.get(
    "/sample/{event_type}",
    response_model=NetworkTrafficInput,
    summary="Preview Sample Synthetic Traffic Event Payload"
)
async def get_sample_event(
    event_type: str = Path(..., description="NORMAL, SCAN, or DOS")
) -> NetworkTrafficInput:
    """Returns a sample synthetic payload without injecting it into the database."""
    clean = event_type.upper().strip()
    if clean in ("SCAN", "PORTSCAN"):
        return SimulationService.create_synthetic_scan()
    elif clean in ("DOS", "DDOS"):
        return SimulationService.create_synthetic_dos()
    else:
        return SimulationService.create_synthetic_normal()
