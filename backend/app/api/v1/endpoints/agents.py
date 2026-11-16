"""Sysadmin Agent Management Endpoints.

Allows administrators to provision new agents, view agent health telemetry,
and deactivate compromised or retired target server agents.
"""

from typing import Optional
from fastapi import APIRouter, Depends, Path, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.api.deps import get_db, get_current_active_sysadmin, get_current_user, get_agent_service
from app.core.exceptions import EntityNotFoundError
from app.schemas.agent import AgentRegisterRequest, AgentRegisterResponse, AgentResponse
from app.schemas.common import PaginatedResponse
from app.services.agent_service import AgentService

router = APIRouter(dependencies=[Depends(get_current_user)])


@router.post(
    "/register",
    response_model=AgentRegisterResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register / Provision New IPDS Agent",
    dependencies=[Depends(get_current_active_sysadmin)]
)
async def register_agent(
    payload: AgentRegisterRequest,
    db: AsyncSession = Depends(get_db),
    agent_service: AgentService = Depends(get_agent_service)
) -> AgentRegisterResponse:
    """Enrolls a new Target Server Agent and generates its API key (shown once)."""
    agent, plaintext_key = await agent_service.register_agent(
        session=db,
        name=payload.name,
        ip_address=payload.ip_address,
        hostname=payload.hostname,
        system_info=payload.system_info
    )
    return AgentRegisterResponse(
        id=agent.id,
        agent_uuid=agent.agent_uuid,
        name=agent.name,
        ip_address=agent.ip_address,
        hostname=agent.hostname,
        api_key=plaintext_key,
        status=agent.status,
        created_at=agent.created_at
    )


@router.get(
    "",
    response_model=PaginatedResponse[AgentResponse],
    summary="List Registered IPDS Agents"
)
async def list_agents(
    status_filter: Optional[str] = Query(None, alias="status", description="Filter by status (ACTIVE, INACTIVE, DISCONNECTED)"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    agent_service: AgentService = Depends(get_agent_service)
) -> PaginatedResponse[AgentResponse]:
    """Retrieves paginated list of all enrolled target server agents."""
    items, total = await agent_service.list_agents(
        session=db,
        status=status_filter,
        page=page,
        page_size=page_size
    )
    total_pages = (total + page_size - 1) // page_size if total > 0 else 1
    return PaginatedResponse(
        items=[AgentResponse.model_validate(ag) for ag in items],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages
    )


@router.get(
    "/{agent_id}",
    response_model=AgentResponse,
    summary="Get Specific Agent Details"
)
async def get_agent(
    agent_id: int = Path(..., ge=1),
    db: AsyncSession = Depends(get_db),
    agent_service: AgentService = Depends(get_agent_service)
) -> AgentResponse:
    """Fetches full telemetry and profile of a single agent."""
    agent = await agent_service.get_agent_by_id(db, agent_id)
    if not agent:
        raise EntityNotFoundError(f"Agent #{agent_id} not found.")
    return AgentResponse.model_validate(agent)


@router.delete(
    "/{agent_id}",
    response_model=AgentResponse,
    summary="Deactivate an IPDS Agent",
    dependencies=[Depends(get_current_active_sysadmin)]
)
async def deactivate_agent(
    agent_id: int = Path(..., ge=1),
    db: AsyncSession = Depends(get_db),
    agent_service: AgentService = Depends(get_agent_service)
) -> AgentResponse:
    """Revokes an agent's access, preventing further ingestion or command polling."""
    agent = await agent_service.deactivate_agent(db, agent_id)
    return AgentResponse.model_validate(agent)


@router.post(
    "/{agent_id}/ping",
    response_model=AgentResponse,
    summary="Ping Target Server Agent"
)
async def ping_agent(
    agent_id: int = Path(..., ge=1),
    db: AsyncSession = Depends(get_db),
    agent_service: AgentService = Depends(get_agent_service)
) -> AgentResponse:
    """Sends an ICMP ping to the target server IP and updates its status (ACTIVE or OFF)."""
    agent, _ = await agent_service.ping_agent(db, agent_id)
    return AgentResponse.model_validate(agent)


@router.post(
    "/ping-all",
    summary="Ping All Target Server Agents"
)
async def ping_all_agents(
    db: AsyncSession = Depends(get_db),
    agent_service: AgentService = Depends(get_agent_service)
):
    """Pings all enrolled target servers concurrently and returns updated status counts."""
    return await agent_service.ping_all_agents(db)
