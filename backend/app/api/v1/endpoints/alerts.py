"""Security incident alerts management endpoints.
"""

from typing import Optional
from fastapi import APIRouter, Depends, Query, Path, status
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from app.api.deps import get_db, get_current_active_sysadmin
from app.core.exceptions import EntityNotFoundError
from app.models.alert import Alert
from app.models.user import User
from app.schemas.common import PaginatedResponse, AttackType, SeverityLevel
from app.schemas.alert import AlertResponse, AlertUpdate

router = APIRouter(dependencies=[Depends(get_current_active_sysadmin)])


@router.get(
    "",
    response_model=PaginatedResponse[AlertResponse],
    summary="List Security Incident Alerts"
)
async def list_alerts(
    attack_type: Optional[AttackType] = Query(None, description="Filter by attack category"),
    severity: Optional[SeverityLevel] = Query(None, description="Filter by severity level"),
    is_resolved: Optional[bool] = Query(None, description="Filter by resolution status"),
    source_ip: Optional[str] = Query(None, description="Filter by source IP"),
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(20, ge=1, le=100, description="Items per page"),
    db: AsyncSession = Depends(get_db)
) -> PaginatedResponse[AlertResponse]:
    """Retrieves paginated security alerts triggered by the detection system."""
    query = select(Alert)
    count_query = select(func.count(Alert.id))

    if attack_type:
        query = query.where(Alert.attack_type == attack_type.value)
        count_query = count_query.where(Alert.attack_type == attack_type.value)
    if severity:
        query = query.where(Alert.severity == severity.value)
        count_query = count_query.where(Alert.severity == severity.value)
    if is_resolved is not None:
        query = query.where(Alert.is_resolved == is_resolved)
        count_query = count_query.where(Alert.is_resolved == is_resolved)
    if source_ip:
        query = query.where(Alert.source_ip == source_ip.strip())
        count_query = count_query.where(Alert.source_ip == source_ip.strip())

    total = (await db.execute(count_query)).scalar() or 0
    offset = (page - 1) * page_size
    items_result = await db.execute(
        query.order_by(Alert.created_at.desc()).offset(offset).limit(page_size)
    )
    items = list(items_result.scalars().all())
    total_pages = (total + page_size - 1) // page_size if total > 0 else 1

    return PaginatedResponse(
        items=[AlertResponse.model_validate(item) for item in items],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages
    )


@router.get(
    "/{alert_id}",
    response_model=AlertResponse,
    summary="Get Specific Incident Alert"
)
async def get_alert(
    alert_id: int = Path(..., ge=1),
    db: AsyncSession = Depends(get_db)
) -> AlertResponse:
    """Fetches full details for a single incident alert."""
    stmt = select(Alert).where(Alert.id == alert_id)
    alert = (await db.execute(stmt)).scalars().first()
    if not alert:
        raise EntityNotFoundError(f"Alert with ID {alert_id} not found.")
    return AlertResponse.model_validate(alert)


@router.patch(
    "/{alert_id}",
    response_model=AlertResponse,
    summary="Update Alert Status or Description"
)
async def update_alert(
    payload: AlertUpdate,
    alert_id: int = Path(..., ge=1),
    db: AsyncSession = Depends(get_db)
) -> AlertResponse:
    """Updates an alert's resolution status or analyst notes."""
    stmt = select(Alert).where(Alert.id == alert_id)
    alert = (await db.execute(stmt)).scalars().first()
    if not alert:
        raise EntityNotFoundError(f"Alert with ID {alert_id} not found.")

    if payload.is_resolved is not None:
        alert.is_resolved = payload.is_resolved
    if payload.description is not None:
        alert.description = payload.description

    await db.commit()
    await db.refresh(alert)
    return AlertResponse.model_validate(alert)
