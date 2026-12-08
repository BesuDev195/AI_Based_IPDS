"""Security utilities, API key authentication, and IP validation.
"""

import ipaddress
from datetime import datetime, timedelta, timezone
from typing import Optional, Dict, Any
import bcrypt
import jwt
from fastapi import Security, HTTPException, status
from fastapi.security.api_key import APIKeyHeader
from app.config import settings

api_key_header = APIKeyHeader(name=settings.API_KEY_HEADER_NAME, auto_error=False)


# ------------------------------------------------------------------------------
# Password Hashing & Verification (bcrypt)
# ------------------------------------------------------------------------------

def hash_password(password: str) -> str:
    """Securely hashes a plaintext password using bcrypt."""
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(password.encode("utf-8"), salt)
    return hashed.decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verifies a plaintext password against a stored bcrypt hash."""
    try:
        return bcrypt.checkpw(
            plain_password.encode("utf-8"),
            hashed_password.encode("utf-8")
        )
    except Exception:
        return False


# ------------------------------------------------------------------------------
# JWT Token Generation & Validation
# ------------------------------------------------------------------------------

def create_access_token(data: Dict[str, Any], expires_delta: Optional[timedelta] = None) -> str:
    """Encodes payload into a signed JWT access token."""
    to_encode = data.copy()
    now = datetime.now(timezone.utc)
    if expires_delta:
        expire = now + expires_delta
    else:
        expire = now + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)

    to_encode.update({
        "exp": expire,
        "iat": now,
    })

    secret = settings.get_jwt_secret()
    token = jwt.encode(to_encode, secret, algorithm=settings.JWT_ALGORITHM)
    return token


def decode_access_token(token: str) -> Dict[str, Any]:
    """Decodes and validates a signed JWT access token.

    Raises:
        jwt.PyJWTError: If token is expired, tampered, or invalid.
    """
    secret = settings.get_jwt_secret()
    return jwt.decode(token, secret, algorithms=[settings.JWT_ALGORITHM])


# ------------------------------------------------------------------------------
# API Key & IP Validation Utilities
# ------------------------------------------------------------------------------

async def verify_api_key(api_key: Optional[str] = Security(api_key_header)) -> Optional[str]:
    """Optional API Key verification for automated agents/sensors."""
    if not settings.API_KEY:
        return "development_bypass"

    if not api_key or api_key != settings.API_KEY:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing API key."
        )
    return api_key


def validate_ip_address(ip_str: str) -> bool:
    """Validates if a string is a valid IPv4 or IPv6 address."""
    try:
        ipaddress.ip_address(ip_str.strip())
        return True
    except ValueError:
        return False


def is_private_ip(ip_str: str) -> bool:
    """Checks if an IP address belongs to RFC 1918 private ranges or loopback."""
    try:
        ip_obj = ipaddress.ip_address(ip_str.strip())
        return ip_obj.is_private or ip_obj.is_loopback
    except ValueError:
        return False


def is_whitelisted_ip(ip_str: str) -> bool:
    """Checks if an IP address is in the configured whitelist (e.g. localhost, loopback)."""
    cleaned = ip_str.strip()
    if cleaned in settings.IP_WHITELIST:
        return True
    try:
        ip_obj = ipaddress.ip_address(cleaned)
        if ip_obj.is_loopback:
            return True
        for whitelisted in settings.IP_WHITELIST:
            if "/" in whitelisted:
                if ip_obj in ipaddress.ip_network(whitelisted, strict=False):
                    return True
            elif cleaned == whitelisted:
                return True
    except ValueError:
        pass
    return False


# ------------------------------------------------------------------------------
# Agent Authentication Credentials
# ------------------------------------------------------------------------------

def hash_agent_key(api_key: str) -> str:
    """Computes SHA-256 hex digest of an agent API key for safe database storage."""
    import hashlib
    return hashlib.sha256(api_key.encode("utf-8")).hexdigest()


def generate_agent_credentials() -> tuple[str, str]:
    """Generates unique (agent_uuid, plaintext_api_key).
    
    The plaintext API key is shown only once upon registration.
    """
    import uuid
    import secrets
    agent_uuid = str(uuid.uuid4())
    raw_token = secrets.token_urlsafe(32)
    plaintext_key = f"ipds_agent_{raw_token}"
    return agent_uuid, plaintext_key

