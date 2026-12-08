"""Network intrusion detection and traffic analysis endpoints.
"""

from typing import Optional, List, Dict, Any
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from app.api.deps import (
    get_db, 
    verify_api_key, 
    get_detection_service, 
    get_current_user, 
    verify_agent_key, 
    verify_agent_or_user,
    get_agent_service
)
from app.models.network_log import NetworkLog
from app.schemas.common import PaginatedResponse
from app.schemas.detection import (
    DetectionRequest,
    DetectionResponse,
    BatchDetectionRequest,
    BatchDetectionResponse,
)
from app.schemas.network_log import NetworkLogResponse, NetworkTrafficInput
from app.services.detection_service import DetectionService

router = APIRouter()


@router.post(
    "/analyze",
    response_model=DetectionResponse,
    status_code=status.HTTP_200_OK,
    summary="Analyze Single Network Flow Event"
)
async def analyze_traffic_event(
    payload: DetectionRequest,
    db: AsyncSession = Depends(get_db),
    auth_entity: Dict[str, Any] = Depends(verify_agent_or_user),
    detection_service: DetectionService = Depends(get_detection_service),
) -> DetectionResponse:
    """Ingests a network flow/traffic event, extracts features, performs ML prediction,

    logs the event to the database, and optionally triggers IP blocking if an attack is identified.
    Accepts requests from both enrolled sensor agents (via X-Agent-Key) and SOC users (via JWT token).
    """
    agent = auth_entity.get("agent")
    agent_id = agent.id if agent else None

    return await detection_service.analyze_event(
        session=db,
        traffic=payload.traffic_data,
        auto_prevent=payload.auto_prevent,
        agent_id=agent_id
    )


@router.post(
    "/batch",
    response_model=BatchDetectionResponse,
    status_code=status.HTTP_200_OK,
    summary="Batch Analyze Network Traffic Events"
)
async def batch_analyze_traffic(
    payload: BatchDetectionRequest,
    db: AsyncSession = Depends(get_db),
    auth_entity: Dict[str, Any] = Depends(verify_agent_or_user),
    detection_service: DetectionService = Depends(get_detection_service),
) -> BatchDetectionResponse:
    """Batch processes multiple network flow events sequentially or in bulk.
    Accepts requests from both enrolled sensor agents (via X-Agent-Key) and SOC users (via JWT token).
    """
    agent = auth_entity.get("agent")
    agent_id = agent.id if agent else None

    return await detection_service.analyze_batch(
        session=db,
        events=payload.events,
        auto_prevent=payload.auto_prevent,
        agent_id=agent_id
    )


@router.post(
    "/heartbeat",
    status_code=status.HTTP_200_OK,
    summary="Agent Heartbeat",
)
async def agent_heartbeat(
    db: AsyncSession = Depends(get_db),
    agent=Depends(verify_agent_key),
    agent_service=Depends(get_agent_service)
):
    """Allows an agent to ping the server to keep its status ACTIVE even if there are no logs."""
    await agent_service.record_heartbeat(db, agent)
    return {"status": "ok", "agent_id": agent.id}


@router.get(
    "/logs",
    response_model=PaginatedResponse[NetworkLogResponse],
    summary="List Analyzed Network Traffic Logs",
    dependencies=[Depends(get_current_user)]
)
async def list_network_logs(
    source_ip: Optional[str] = Query(None, description="Filter by source IP"),
    is_attack: Optional[bool] = Query(None, description="Filter by attack status"),
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(20, ge=1, le=100, description="Items per page"),
    db: AsyncSession = Depends(get_db)
) -> PaginatedResponse[NetworkLogResponse]:
    """Retrieves paginated network traffic flow logs from the database."""
    query = select(NetworkLog)
    count_query = select(func.count(NetworkLog.id))

    if source_ip:
        query = query.where(NetworkLog.source_ip == source_ip.strip())
        count_query = count_query.where(NetworkLog.source_ip == source_ip.strip())

    if is_attack is not None:
        query = query.where(NetworkLog.is_attack == is_attack)
        count_query = count_query.where(NetworkLog.is_attack == is_attack)

    total = (await db.execute(count_query)).scalar() or 0
    offset = (page - 1) * page_size
    items_result = await db.execute(
        query.order_by(NetworkLog.created_at.desc()).offset(offset).limit(page_size)
    )
    items = list(items_result.scalars().all())
    total_pages = (total + page_size - 1) // page_size if total > 0 else 1

    return PaginatedResponse(
        items=[NetworkLogResponse.model_validate(item) for item in items],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages
    )
