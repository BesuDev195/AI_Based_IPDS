"""Health and system status check endpoints.
"""

from typing import Dict, Any
from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession
from app.config import settings
from app.api.deps import get_db
from app.ml.model_loader import ml_model_loader

router = APIRouter()


@router.get("", summary="System Health Check")
async def health_check(db: AsyncSession = Depends(get_db)) -> Dict[str, Any]:
    """Returns the operational status of the API, Database, ML model, and Prevention engine."""
    # Check Database connection
    db_status = "healthy"
    try:
        await db.execute(text("SELECT 1"))
    except Exception as exc:
        db_status = f"unhealthy: {str(exc)}"

    ml_status = ml_model_loader.get_status()

    return {
        "status": "online",
        "service": settings.PROJECT_NAME,
        "environment": settings.APP_ENV,
        "database": {
            "status": db_status,
            "engine": "sqlite" if settings.DATABASE_URL.startswith("sqlite") else "postgresql",
        },
        "machine_learning": {
            "model_loaded": ml_status.get("loaded", False),
            "is_fallback_mode": ml_status.get("is_fallback", True),
            "model_type": ml_status.get("model_type"),
            "supported_classes": ml_status.get("classes", []),
            "version": ml_status.get("version"),
        },
        "prevention_system": {
            "auto_prevention_enabled": settings.AUTO_PREVENTION_ENABLED,
            "firewall_backend": settings.FIREWALL_BACKEND,
            "confidence_threshold": settings.DETECTION_CONFIDENCE_THRESHOLD,
            "default_block_duration_minutes": settings.DEFAULT_BLOCK_DURATION_MINUTES,
        }
    }
