"""Authentication Service handling credential verification, user management, and sysadmin provisioning.
"""

from typing import Optional
from sqlalchemy import select, or_, func
from sqlalchemy.ext.asyncio import AsyncSession
from app.config import settings
from app.core.logging import logger
from app.core.security import hash_password, verify_password
from app.models.user import User
from app.schemas.auth import UserCreate, UserRole


class AuthService:
    """Service encapsulating authentication, password validation, and user operations."""

    async def authenticate_user(
        self,
        session: AsyncSession,
        username_or_email: str,
        password: str
    ) -> Optional[User]:
        """Authenticates a user by either username or email.

        Uses parameterized exact-equality checks to eliminate SQL injection and wildcard
        injection (% and _) vulnerabilities.

        Returns User if valid and active, else None.
        """
        cleaned_identifier = username_or_email.strip().lower()
        stmt = select(User).where(
            or_(
                func.lower(User.username) == cleaned_identifier,
                func.lower(User.email) == cleaned_identifier
            )
        )
        result = await session.execute(stmt)
        user: Optional[User] = result.scalars().first()

        if not user:
            # Prevent timing attacks with dummy verification
            verify_password("dummy", "$2b$12$e8Y6lF1H9Z2zLq4YkG3uEeH7/M4s1Q7P8W.Y5Y/E4W6Y8Z1X2C3D.")
            logger.warning(f"Failed authentication attempt for unknown identifier: {cleaned_identifier}")
            return None

        if not verify_password(password, user.password_hash):
            logger.warning(f"Failed authentication attempt for user '{user.username}' (Invalid password)")
            return None

        if not user.is_active:
            logger.warning(f"Authentication rejected for deactivated user '{user.username}'")
            return None

        logger.info(f"User '{user.username}' ({user.role}) successfully authenticated.")
        return user

    async def get_user_by_id(self, session: AsyncSession, user_id: int) -> Optional[User]:
        """Fetches user by primary key ID."""
        stmt = select(User).where(User.id == user_id)
        return (await session.execute(stmt)).scalars().first()

    async def get_user_by_username(self, session: AsyncSession, username: str) -> Optional[User]:
        """Fetches user by username using parameterized case-insensitive equality."""
        stmt = select(User).where(func.lower(User.username) == username.strip().lower())
        return (await session.execute(stmt)).scalars().first()

    async def get_user_by_email(self, session: AsyncSession, email: str) -> Optional[User]:
        """Fetches user by email address using parameterized case-insensitive equality."""
        stmt = select(User).where(func.lower(User.email) == email.strip().lower())
        return (await session.execute(stmt)).scalars().first()

    async def create_user(self, session: AsyncSession, user_in: UserCreate) -> User:
        """Creates a new user with securely hashed password."""
        hashed = hash_password(user_in.password)
        new_user = User(
            username=user_in.username.strip(),
            email=user_in.email.strip().lower(),
            password_hash=hashed,
            role=user_in.role.value if hasattr(user_in.role, "value") else str(user_in.role),
            is_active=True
        )
        session.add(new_user)
        await session.commit()
        await session.refresh(new_user)
        logger.info(f"Created new user '{new_user.username}' with role '{new_user.role}'.")
        return new_user

    async def update_user_profile(self, session: AsyncSession, user: User, username: Optional[str] = None, email: Optional[str] = None) -> User:
        """Updates the username and/or email for a user."""
        if username:
            user.username = username.strip()
        if email:
            user.email = email.strip().lower()
        await session.commit()
        await session.refresh(user)
        logger.info(f"Updated profile for user ID {user.id}")
        return user

    async def change_password(self, session: AsyncSession, user: User, new_password: str) -> None:
        """Changes the user's password."""
        user.password_hash = hash_password(new_password)
        await session.commit()
        logger.info(f"Password changed for user ID {user.id}")

    async def initialize_first_sysadmin(self, session: AsyncSession) -> Optional[User]:
        """Provisions the initial Sysadmin account on startup if no admin exists."""
        stmt = select(User).where(User.role == UserRole.SYSADMIN.value)
        existing_admin = (await session.execute(stmt)).scalars().first()

        if existing_admin:
            logger.debug(f"Sysadmin account already exists ('{existing_admin.username}'). Skipping bootstrap.")
            return existing_admin

        # Create initial sysadmin using configured credentials
        admin_username = settings.FIRST_SYSADMIN_USERNAME.strip()
        admin_email = settings.FIRST_SYSADMIN_EMAIL.strip().lower()
        admin_password = settings.FIRST_SYSADMIN_PASSWORD

        logger.info(f"Bootstrapping initial Sysadmin account: '{admin_username}' <{admin_email}>...")

        hashed_pw = hash_password(admin_password)
        first_admin = User(
            username=admin_username,
            email=admin_email,
            password_hash=hashed_pw,
            role=UserRole.SYSADMIN.value,
            is_active=True
        )
        session.add(first_admin)
        await session.commit()
        await session.refresh(first_admin)
        logger.info(f"Initial Sysadmin account '{admin_username}' provisioned successfully.")
        return first_admin


_auth_service_instance: Optional[AuthService] = None


def get_auth_service() -> AuthService:
    """Dependency provider for AuthService singleton."""
    global _auth_service_instance
    if _auth_service_instance is None:
        _auth_service_instance = AuthService()
    return _auth_service_instance
