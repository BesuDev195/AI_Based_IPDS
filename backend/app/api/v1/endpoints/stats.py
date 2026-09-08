"""Dashboard summary and intrusion statistics endpoints.
"""

from typing import Dict, Any
from fastapi import APIRouter, Depends
from sqlalchemy import select, func, or_
from sqlalchemy.ext.asyncio import AsyncSession
from app.api.deps import get_db, get_current_active_sysadmin
from app.models.alert import Alert
from app.models.network_log import NetworkLog
from app.models.blocked_ip import BlockedIP
from app.models.agent import Agent
from app.models.prevention_command import PreventionCommand
from app.schemas.common import AttackType, CommandStatus, AgentStatus

router = APIRouter()


@router.get(
    "/summary",
    summary="Dashboard Metrics and Intrusion Statistics",
    dependencies=[Depends(get_current_active_sysadmin)]
)
async def get_dashboard_summary(db: AsyncSession = Depends(get_db)) -> Dict[str, Any]:
    """Aggregates high-level metrics for the NIDPS monitoring dashboard."""
    # 1. Total network events
    total_logs = (await db.execute(select(func.count(NetworkLog.id)))).scalar() or 0

    # 2. Total attacks vs benign
    total_attacks = (
        await db.execute(select(func.count(NetworkLog.id)).where(NetworkLog.is_attack.is_(True)))
    ).scalar() or 0
    total_benign = total_logs - total_attacks

    # 3. Breakdown by attack class (support both DoS/DOS and PortScan/SCAN)
    dos_count = (
        await db.execute(
            select(func.count(NetworkLog.id)).where(
                or_(
                    NetworkLog.prediction == AttackType.DOS.value,
                    NetworkLog.prediction == "DOS",
                    NetworkLog.prediction == "DoS"
                )
            )
        )
    ).scalar() or 0

    portscan_count = (
        await db.execute(
            select(func.count(NetworkLog.id)).where(
                or_(
                    NetworkLog.prediction == AttackType.PORT_SCAN.value,
                    NetworkLog.prediction == "SCAN",
                    NetworkLog.prediction == "PortScan"
                )
            )
        )
    ).scalar() or 0

    # 4. Active blocked IPs
    active_blocks = (
        await db.execute(select(func.count(BlockedIP.id)).where(BlockedIP.is_active.is_(True)))
    ).scalar() or 0

    # 5. Unresolved alerts
    unresolved_alerts = (
        await db.execute(select(func.count(Alert.id)).where(Alert.is_resolved.is_(False)))
    ).scalar() or 0

    # 6. Target Server IPDS Agent Statistics
    total_agents = (await db.execute(select(func.count(Agent.id)))).scalar() or 0
    active_agents = (
        await db.execute(
            select(func.count(Agent.id)).where(
                Agent.is_active.is_(True),
                Agent.status == AgentStatus.ACTIVE.value
            )
        )
    ).scalar() or 0

    # 7. Prevention Command Statistics
    pending_commands = (
        await db.execute(
            select(func.count(PreventionCommand.id)).where(
                PreventionCommand.status == CommandStatus.PENDING.value
            )
        )
    ).scalar() or 0
    executed_commands = (
        await db.execute(
            select(func.count(PreventionCommand.id)).where(
                PreventionCommand.status == CommandStatus.EXECUTED.value
            )
        )
    ).scalar() or 0

    return {
        "network_traffic": {
            "total_events_analyzed": total_logs,
            "benign_events": total_benign,
            "total_attacks_detected": total_attacks,
            "attack_percentage": round((total_attacks / total_logs * 100), 2) if total_logs > 0 else 0.0,
        },
        "attack_breakdown": {
            "DoS": dos_count,
            "PortScan": portscan_count,
            "SCAN": portscan_count,
            "DOS": dos_count,
        },
        "prevention_stats": {
            "active_blocked_ips": active_blocks,
            "unresolved_alerts": unresolved_alerts,
            "pending_commands": pending_commands,
            "executed_commands": executed_commands,
        },
        "agent_stats": {
            "total_agents": total_agents,
            "active_agents": active_agents,
        }
    }
