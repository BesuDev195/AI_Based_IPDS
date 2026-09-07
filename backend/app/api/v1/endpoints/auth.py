"""Authentication and Sysadmin User Endpoints.
"""

from datetime import timedelta
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.ext.asyncio import AsyncSession
from app.config import settings
from app.api.deps import get_db, get_auth_service, get_current_active_sysadmin
from app.core.security import create_access_token
from app.models.user import User
from app.schemas.auth import LoginRequest, Token, UserResponse
from app.services.auth_service import AuthService

router = APIRouter()


@router.post(
    "/login",
    response_model=Token,
    summary="Sysadmin Login (JSON Body)",
    description="Authenticates Sysadmin with username or email and returns a JWT access token."
)
async def login(
    payload: LoginRequest,
    db: AsyncSession = Depends(get_db),
    auth_service: AuthService = Depends(get_auth_service)
) -> Token:
    """Authenticates sysadmin credentials submitted via JSON payload."""
    user = await auth_service.authenticate_user(
        session=db,
        username_or_email=payload.username_or_email,
        password=payload.password
    )
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username/email or password.",
            headers={"WWW-Authenticate": "Bearer"}
        )

    expires_delta = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    token_str = create_access_token(
        data={"sub": str(user.id), "username": user.username, "role": user.role},
        expires_delta=expires_delta
    )

    return Token(
        access_token=token_str,
        token_type="bearer",
        role=user.role,
        expires_in_minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES
    )


@router.post(
    "/login/oauth2",
    response_model=Token,
    summary="Sysadmin Login (Form Data for Swagger UI)",
    description="OAuth2 password flow for interactive Swagger UI documentation."
)
async def login_oauth2(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: AsyncSession = Depends(get_db),
    auth_service: AuthService = Depends(get_auth_service)
) -> Token:
    """Authenticates credentials submitted via OAuth2 form data."""
    user = await auth_service.authenticate_user(
        session=db,
        username_or_email=form_data.username,
        password=form_data.password
    )
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username/email or password.",
            headers={"WWW-Authenticate": "Bearer"}
        )

    expires_delta = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    token_str = create_access_token(
        data={"sub": str(user.id), "username": user.username, "role": user.role},
        expires_delta=expires_delta
    )

    return Token(
        access_token=token_str,
        token_type="bearer",
        role=user.role,
        expires_in_minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES
    )


@router.get(
    "/me",
    response_model=UserResponse,
    summary="Get Current Authenticated Sysadmin Profile",
    description="Protected endpoint returning the profile of the currently logged-in Sysadmin."
)
async def get_me(
    current_user: User = Depends(get_current_active_sysadmin)
) -> UserResponse:
    """Returns the authenticated sysadmin's account information (excludes password hash)."""
    return UserResponse.model_validate(current_user)


@router.post(
    "/logout",
    summary="Sysadmin Logout",
    description="Acknowledges client-side token discard."
)
async def logout(
    current_user: User = Depends(get_current_active_sysadmin)
):
    """Logs out the active session."""
    return {
        "message": f"Sysadmin '{current_user.username}' successfully logged out.",
        "status": "success"
    }
