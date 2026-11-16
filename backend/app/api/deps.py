from typing import Optional, Dict, Any
import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from fastapi.security.api_key import APIKeyHeader
from sqlalchemy.ext.asyncio import AsyncSession
from app.config import settings
from app.core.security import verify_api_key, decode_access_token
from app.db.session import get_db
from app.models.user import User
from app.models.agent import Agent
from app.schemas.auth import UserRole
from app.services.auth_service import AuthService, get_auth_service
from app.services.agent_service import AgentService, get_agent_service
from app.services.detection_service import DetectionService, get_detection_service
from app.services.prevention_service import PreventionService, get_prevention_service

oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl=f"{settings.API_V1_STR}/auth/login/oauth2",
    auto_error=False
)

agent_key_header = APIKeyHeader(name=settings.AGENT_API_KEY_HEADER, auto_error=False)


async def get_current_user(
    token: Optional[str] = Depends(oauth2_scheme),
    db: AsyncSession = Depends(get_db),
    auth_service: AuthService = Depends(get_auth_service)
) -> User:
    """Validates JWT bearer token and returns the current active User.

    Raises:
        HTTPException 401: If token is missing, expired, or invalid.
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate authentication credentials.",
        headers={"WWW-Authenticate": "Bearer"},
    )

    if not token:
        raise credentials_exception

    try:
        payload = decode_access_token(token)
        user_id_str = payload.get("sub")
        if user_id_str is None:
            raise credentials_exception
        user_id = int(user_id_str)
    except (jwt.PyJWTError, ValueError):
        raise credentials_exception

    user = await auth_service.get_user_by_id(db, user_id=user_id)
    if user is None:
        raise credentials_exception

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is deactivated."
        )

    return user


async def get_current_active_sysadmin(
    current_user: User = Depends(get_current_user)
) -> User:
    """Verifies that the authenticated user possesses the SYSADMIN role."""
    if current_user.role != UserRole.SYSADMIN.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access forbidden: Requires Sysadmin privileges."
        )
    return current_user


async def verify_agent_key(
    api_key: Optional[str] = Depends(agent_key_header),
    db: AsyncSession = Depends(get_db),
    agent_service: AgentService = Depends(get_agent_service)
) -> Agent:
    """Validates the Target Server IPDS Agent API key and returns the Agent."""
    if not api_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing required agent authentication key in header."
        )
    agent = await agent_service.authenticate_agent(db, api_key)
    if not agent:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or deactivated agent credentials."
        )
    return agent


async def verify_agent_or_user(
    api_key: Optional[str] = Depends(agent_key_header),
    token: Optional[str] = Depends(oauth2_scheme),
    db: AsyncSession = Depends(get_db),
    agent_service: AgentService = Depends(get_agent_service),
    auth_service: AuthService = Depends(get_auth_service)
) -> Dict[str, Any]:
    """Validates either an Agent (via X-Agent-Key header) or an authenticated SOC User (via JWT token).

    Allows Flow Inspector dashboard testing as an authenticated user as well as remote Agent telemetry ingestion.
    """
    # 1. Try agent authentication if X-Agent-Key header is present
    if api_key:
        agent = await agent_service.authenticate_agent(db, api_key)
        if agent:
            await agent_service.record_heartbeat(db, agent)
            return {"agent": agent, "user": None}
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or deactivated agent credentials."
        )

    # 2. Try user JWT authentication if Bearer token is present
    if token:
        try:
            payload = decode_access_token(token)
            user_id_str = payload.get("sub")
            if user_id_str is not None:
                user = await auth_service.get_user_by_id(db, user_id=int(user_id_str))
                if user and user.is_active:
                    return {"agent": None, "user": user}
        except Exception:
            pass

    # 3. Neither valid agent key nor valid user token provided
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Authentication required: Provide a valid Agent Key or User Bearer Token."
    )


__all__ = [
    "get_db",
    "verify_api_key",
    "verify_agent_key",
    "verify_agent_or_user",
    "get_auth_service",
    "get_agent_service",
    "get_detection_service",
    "get_prevention_service",
    "get_current_user",
    "get_current_active_sysadmin",
]
