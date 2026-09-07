"""Central API v1 router combining all endpoint modules.
"""

from fastapi import APIRouter
from app.api.v1.endpoints import health, auth, detection, alerts, prevention, stats

api_router = APIRouter()

api_router.include_router(health.router, prefix="/health", tags=["Health & Status"])
api_router.include_router(auth.router, prefix="/auth", tags=["Sysadmin Authentication"])
api_router.include_router(detection.router, prefix="/detection", tags=["Intrusion Detection"])
api_router.include_router(alerts.router, prefix="/alerts", tags=["Incident Alerts"])
api_router.include_router(prevention.router, prefix="/prevention", tags=["Intrusion Prevention"])
api_router.include_router(stats.router, prefix="/stats", tags=["Dashboard Statistics"])
