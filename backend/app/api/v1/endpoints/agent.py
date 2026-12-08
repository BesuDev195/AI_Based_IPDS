"""Target Server IPDS Agent Communication Endpoints.

Dedicated interface for the future Target Server IPDS Agent to:
1. Send periodic health heartbeats.
2. Ingest single or batch network traffic / firewall logs.
3. Fetch pending iptables prevention commands.
4. Report back command execution statuses (EXECUTED / FAILED).
"""

from typing import List, Optional
from fastapi import APIRouter, Depends, Path, status, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from app.api.deps import get_db, verify_agent_key, get_agent_service, get_detection_service, get_prevention_service
from app.models.agent import Agent
from app.schemas.agent import (
    AgentHeartbeatRequest,
    AgentHeartbeatResponse,
    AgentCommandResponse,
    CommandStatusReportRequest,
    AgentLogIngestRequest,
    AgentBatchLogIngestRequest,
)
from app.schemas.detection import DetectionResponse, BatchDetectionResponse
from app.services.agent_service import AgentService
from app.services.detection_service import DetectionService
from app.services.prevention_service import PreventionService

router = APIRouter(dependencies=[Depends(verify_agent_key)])


@router.post(
    "/heartbeat",
    response_model=AgentHeartbeatResponse,
    summary="Agent Health Heartbeat",
    status_code=status.HTTP_200_OK
)
async def agent_heartbeat(
    payload: AgentHeartbeatRequest,
    current_agent: Agent = Depends(verify_agent_key),
    db: AsyncSession = Depends(get_db),
    agent_service: AgentService = Depends(get_agent_service),
    prevention_service: PreventionService = Depends(get_prevention_service)
) -> AgentHeartbeatResponse:
    """Updates agent last-seen timestamp and returns the count of queued commands."""
    await agent_service.record_heartbeat(db, current_agent, system_info=payload.system_info)
    pending_cmds = await prevention_service.get_pending_commands_for_agent(
        db, agent_id=current_agent.id, auto_mark_sent=False
    )
    return AgentHeartbeatResponse(
        status="OK",
        agent_uuid=current_agent.agent_uuid,
        pending_commands_count=len(pending_cmds)
    )


@router.post(
    "/logs",
    response_model=DetectionResponse,
    summary="Ingest Single Network / Firewall Log",
    status_code=status.HTTP_200_OK
)
async def ingest_agent_log(
    payload: AgentLogIngestRequest,
    current_agent: Agent = Depends(verify_agent_key),
    db: AsyncSession = Depends(get_db),
    detection_service: DetectionService = Depends(get_detection_service)
) -> DetectionResponse:
    """Ingests a network log from the IPDS agent, analyzes it, and stores the audit record."""
    try:
        return await detection_service.analyze_event(
            session=db,
            traffic=payload.log_data,
            auto_prevent=payload.auto_prevent,
            agent_id=current_agent.id
        )
    except ValueError as val_err:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Malformed log data: {val_err}"
        )


@router.post(
    "/logs/batch",
    response_model=BatchDetectionResponse,
    summary="Ingest Batch of Logs from Agent",
    status_code=status.HTTP_200_OK
)
async def ingest_agent_logs_batch(
    payload: AgentBatchLogIngestRequest,
    current_agent: Agent = Depends(verify_agent_key),
    db: AsyncSession = Depends(get_db),
    detection_service: DetectionService = Depends(get_detection_service)
) -> BatchDetectionResponse:
    """Batch ingests network traffic and firewall events from the agent."""
    try:
        return await detection_service.analyze_batch(
            session=db,
            events=payload.logs,
            auto_prevent=payload.auto_prevent,
            agent_id=current_agent.id
        )
    except ValueError as val_err:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Malformed batch log data: {val_err}"
        )


@router.get(
    "/commands/pending",
    response_model=List[AgentCommandResponse],
    summary="Fetch Pending Prevention Commands",
    status_code=status.HTTP_200_OK
)
async def get_pending_commands(
    current_agent: Agent = Depends(verify_agent_key),
    db: AsyncSession = Depends(get_db),
    prevention_service: PreventionService = Depends(get_prevention_service)
) -> List[AgentCommandResponse]:
    """Retrieves all pending firewall commands for this agent and marks them SENT."""
    commands = await prevention_service.get_pending_commands_for_agent(
        db, agent_id=current_agent.id, auto_mark_sent=True
    )
    return [AgentCommandResponse.model_validate(cmd) for cmd in commands]


@router.post(
    "/commands/{command_id}/status",
    response_model=AgentCommandResponse,
    summary="Report Command Execution Outcome",
    status_code=status.HTTP_200_OK
)
async def report_command_status(
    command_id: int = Path(..., ge=1),
    payload: CommandStatusReportRequest = ...,
    current_agent: Agent = Depends(verify_agent_key),
    db: AsyncSession = Depends(get_db),
    prevention_service: PreventionService = Depends(get_prevention_service)
) -> AgentCommandResponse:
    """Agent reports whether iptables execution succeeded (EXECUTED) or encountered an error (FAILED)."""
    updated_cmd = await prevention_service.report_command_status(
        session=db,
        command_id=command_id,
        status=payload.status,
        error_message=payload.error_message
    )
    return AgentCommandResponse.model_validate(updated_cmd)
