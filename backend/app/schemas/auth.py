"""Pydantic schemas for Authentication, Authorization, and User management.
"""

from datetime import datetime
from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field, EmailStr


class UserRole(str, Enum):
    """User authorization roles."""
    SYSADMIN = "SYSADMIN"
    ANALYST = "ANALYST"


class LoginRequest(BaseModel):
    """Payload for Sysadmin login."""
    username_or_email: str = Field(..., description="Username or Email address", examples=["sysadmin"])
    password: str = Field(..., min_length=6, description="Account password", examples=["Admin@NIDPS2026!"])


class Token(BaseModel):
    """JWT Access Token response returned upon successful authentication."""
    access_token: str = Field(..., description="Signed JWT access token")
    token_type: str = Field(default="bearer", description="Token type")
    role: str = Field(default=UserRole.SYSADMIN.value, description="Assigned role")
    expires_in_minutes: int = Field(..., description="Token validity lifetime")


class TokenData(BaseModel):
    """Payload decoded from JWT token claims."""
    user_id: Optional[int] = None
    username: Optional[str] = None
    role: Optional[str] = None


class UserResponse(BaseModel):
    """Public user profile returned by API (omits password hash)."""
    id: int
    username: str
    email: str
    role: str
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class UserCreate(BaseModel):
    """Payload for creating a new user."""
    username: str = Field(..., min_length=3, max_length=50)
    email: str = Field(..., max_length=255)
    password: str = Field(..., min_length=8)
    role: UserRole = Field(default=UserRole.SYSADMIN)


class UserUpdate(BaseModel):
    """Payload for updating user profile."""
    username: Optional[str] = Field(None, min_length=3, max_length=50)
    email: Optional[str] = Field(None, max_length=255)


class PasswordChangeRequest(BaseModel):
    """Payload for changing sysadmin password."""
    current_password: str = Field(..., min_length=6)
    new_password: str = Field(..., min_length=8)
