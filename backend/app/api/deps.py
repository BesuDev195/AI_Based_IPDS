from typing import Optional
import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.ext.asyncio import AsyncSession
from app.config import settings
from app.core.security import verify_api_key, decode_access_token
from app.db.session import get_db
from app.models.user import User
from app.schemas.auth import UserRole
from app.services.auth_service import AuthService, get_auth_service
from app.services.detection_service import DetectionService, get_detection_service
from app.services.prevention_service import PreventionService, get_prevention_service

oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl=f"{settings.API_V1_STR}/auth/login/oauth2",
    auto_error=False
)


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


__all__ = [
    "get_db",
    "verify_api_key",
    "get_auth_service",
    "get_detection_service",
    "get_prevention_service",
    "get_current_user",
    "get_current_active_sysadmin",
]
