"""SQLAlchemy model for Blocked IP addresses and firewall rules.
"""

from datetime import datetime
from typing import Optional
from sqlalchemy import String, Integer, Boolean, DateTime, Text, Index
from sqlalchemy.orm import Mapped, mapped_column
from app.db.base import Base, TimestampMixin, utc_now


class BlockedIP(Base, TimestampMixin):
    __tablename__ = "blocked_ips"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True, autoincrement=True)

    ip_address: Mapped[str] = mapped_column(String(45), nullable=False, unique=True, index=True)
    reason: Mapped[str] = mapped_column(String(255), nullable=False)
    attack_type: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)

    # Prevention metadata
    firewall_backend: Mapped[str] = mapped_column(String(30), nullable=False, default="simulation")
    generated_rule: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    auto_blocked: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    # Status and Expiration
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, index=True)
    blocked_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    expires_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True, index=True)
    unblocked_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    unblock_reason: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    __table_args__ = (
        Index("idx_blocked_ip_active_expiry", "is_active", "expires_at"),
    )

    def __repr__(self) -> str:
        return f"<BlockedIP(id={self.id}, ip={self.ip_address}, active={self.is_active}, reason={self.reason})>"
