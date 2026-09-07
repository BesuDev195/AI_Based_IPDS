"""Dashboard summary and intrusion statistics endpoints.
"""

from typing import Dict, Any
from fastapi import APIRouter, Depends
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from app.api.deps import get_db, get_current_active_sysadmin
from app.models.alert import Alert
from app.models.network_log import NetworkLog
from app.models.blocked_ip import BlockedIP
from app.schemas.common import AttackType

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

    # 3. Breakdown by attack class
    dos_count = (
        await db.execute(select(func.count(NetworkLog.id)).where(NetworkLog.prediction == AttackType.DOS.value))
    ).scalar() or 0

    portscan_count = (
        await db.execute(select(func.count(NetworkLog.id)).where(NetworkLog.prediction == AttackType.PORT_SCAN.value))
    ).scalar() or 0

    # 4. Active blocked IPs
    active_blocks = (
        await db.execute(select(func.count(BlockedIP.id)).where(BlockedIP.is_active.is_(True)))
    ).scalar() or 0

    # 5. Unresolved alerts
    unresolved_alerts = (
        await db.execute(select(func.count(Alert.id)).where(Alert.is_resolved.is_(False)))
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
        },
        "prevention_stats": {
            "active_blocked_ips": active_blocks,
            "unresolved_alerts": unresolved_alerts,
        }
    }
