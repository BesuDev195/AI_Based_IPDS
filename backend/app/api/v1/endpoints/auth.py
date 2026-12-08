"""Authentication and Sysadmin User Endpoints.
"""

from datetime import timedelta
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.ext.asyncio import AsyncSession
from app.config import settings
from app.api.deps import get_db, get_auth_service, get_current_active_sysadmin, get_current_user
from app.core.security import create_access_token
from app.models.user import User
from app.schemas.auth import LoginRequest, Token, UserResponse, UserUpdate, PasswordChangeRequest, UserCreate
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
    current_user: User = Depends(get_current_user)
) -> UserResponse:
    """Returns the authenticated sysadmin's account information (excludes password hash)."""
    return UserResponse.model_validate(current_user)


@router.post(
    "/logout",
    summary="Sysadmin Logout",
    description="Acknowledges client-side token discard."
)
async def logout(
    current_user: User = Depends(get_current_user)
):
    """Logs out the active session."""
    return {
        "message": f"Sysadmin '{current_user.username}' successfully logged out.",
        "status": "success"
    }


@router.patch(
    "/me",
    response_model=UserResponse,
    summary="Update Profile",
    description="Updates the authenticated user's username or email."
)
async def update_profile(
    payload: UserUpdate,
    db: AsyncSession = Depends(get_db),
    auth_service: AuthService = Depends(get_auth_service),
    current_user: User = Depends(get_current_user)
) -> UserResponse:
    """Updates the sysadmin's profile details."""
    updated_user = await auth_service.update_user_profile(
        session=db,
        user=current_user,
        username=payload.username,
        email=payload.email
    )
    return UserResponse.model_validate(updated_user)


@router.post(
    "/me/password",
    summary="Change Password",
    description="Changes the authenticated user's password."
)
async def change_password(
    payload: PasswordChangeRequest,
    db: AsyncSession = Depends(get_db),
    auth_service: AuthService = Depends(get_auth_service),
    current_user: User = Depends(get_current_user)
):
    """Changes the password after verifying the current one."""
    from app.core.security import verify_password
    if not verify_password(payload.current_password, current_user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Incorrect current password."
        )
    await auth_service.change_password(db, current_user, payload.new_password)
    return {"message": "Password changed successfully", "status": "success"}


@router.post(
    "/users",
    response_model=UserResponse,
    summary="Create New User",
    description="Allows a sysadmin to create another user account."
)
async def create_user(
    payload: UserCreate,
    db: AsyncSession = Depends(get_db),
    auth_service: AuthService = Depends(get_auth_service),
    current_user: User = Depends(get_current_active_sysadmin)
) -> UserResponse:
    """Creates a new user (Sysadmin only)."""
    # Check if username or email already exists
    existing_user_by_name = await auth_service.get_user_by_username(db, payload.username)
    if existing_user_by_name:
        raise HTTPException(status_code=400, detail="Username already exists")
        
    existing_user_by_email = await auth_service.get_user_by_email(db, payload.email)
    if existing_user_by_email:
        raise HTTPException(status_code=400, detail="Email already exists")

    new_user = await auth_service.create_user(db, payload)
    return UserResponse.model_validate(new_user)

