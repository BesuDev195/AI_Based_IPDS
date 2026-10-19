"""FastAPI Application Entry Point.

Configures application lifespan, CORS middleware, exception handlers, and routing.
"""

import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import settings
from app.core.logging import logger
from app.core.exceptions import register_exception_handlers
from app.db.session import init_db
from app.db.supabase import get_supabase_client
from app.ml.model_loader import ml_model_loader
from app.api.v1.router import api_router


async def _periodic_agent_ping_worker():
    """Background task to periodically ping enrolled target agent devices (servers, PCs, etc.)."""
    from app.db.session import AsyncSessionLocal
    from app.services.agent_service import get_agent_service

    interval = settings.AGENT_PING_INTERVAL_SECONDS
    logger.info(f"Started periodic agent ping health worker (interval: {interval}s)")

    while True:
        try:
            await asyncio.sleep(interval)
            async with AsyncSessionLocal() as session:
                agent_service = get_agent_service()
                res = await agent_service.ping_all_agents(session)
                if res["total"] > 0:
                    logger.debug(f"[Ping Health Check] {res['total']} agents: {res['active']} ACTIVE, {res['off']} OFF")
        except asyncio.CancelledError:
            logger.info("Stopping periodic agent ping worker.")
            break
        except Exception as e:
            logger.error(f"[Ping Health Check Worker Error]: {e}")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan context manager for startup and shutdown routines."""
    # 1. Startup Routine
    logger.info("=" * 60)
    logger.info(f"Starting {settings.PROJECT_NAME}")
    logger.info(f"Environment: {settings.APP_ENV} | Debug: {settings.DEBUG}")
    logger.info("=" * 60)

    # Initialize database tables
    await init_db()

    # Bootstrap initial Sysadmin account if not present
    from app.db.session import AsyncSessionLocal
    from app.services.auth_service import get_auth_service
    async with AsyncSessionLocal() as session:
        await get_auth_service().initialize_first_sysadmin(session)

    # Initialize Supabase client (if credentials provided)
    get_supabase_client()

    # Load machine learning model (or enable heuristic fallback)
    ml_model_loader.load()

    # Start periodic agent ping worker
    ping_worker_task = asyncio.create_task(_periodic_agent_ping_worker())

    yield

    # 2. Shutdown Routine
    logger.info(f"Shutting down {settings.PROJECT_NAME} gracefully...")
    ping_worker_task.cancel()
    try:
        await ping_worker_task
    except asyncio.CancelledError:
        pass


def create_application() -> FastAPI:
    """Application factory for FastAPI."""
    app = FastAPI(
        title=settings.PROJECT_NAME,
        description=(
            "AI-Based Network Intrusion Detection and Prevention System (AI-NIDPS) API. "
            "Features real-time network flow inspection, machine learning intrusion classification "
            "(DoS, BENIGN), and automated firewall IP mitigation."
        ),
        version="1.0.0",
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        lifespan=lifespan
    )

    # Configure CORS for React frontend
    origins = settings.CORS_ORIGINS
    logger.info(f"Configuring CORS with allowed origins: {origins}")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Register custom domain exception handlers
    register_exception_handlers(app)

    # Mount API V1 routes
    app.include_router(api_router, prefix=settings.API_V1_STR)

    @app.get("/", tags=["Root"], summary="Root Health & Documentation Link")
    async def root():
        return {
            "message": f"Welcome to {settings.PROJECT_NAME}",
            "version": "1.0.0",
            "status": "online",
            "docs": "/docs",
            "api_v1": settings.API_V1_STR
        }

    return app


app = create_application()


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG
    )
