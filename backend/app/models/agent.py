"""SQLAlchemy model for Target Server IPDS Agents.
"""

from datetime import datetime
from typing import Optional, List, Dict, Any
from sqlalchemy import String, Integer, Boolean, DateTime, JSON, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import Base, TimestampMixin, utc_now


class Agent(Base, TimestampMixin):
    __tablename__ = "agents"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True, autoincrement=True)
    agent_uuid: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    hostname: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    ip_address: Mapped[str] = mapped_column(String(45), nullable=False, index=True)
    
    # Securely stored hash of agent pre-shared key/token
    api_key_hash: Mapped[str] = mapped_column(String(128), nullable=False, index=True)

    # Status: ACTIVE, INACTIVE, DISCONNECTED
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="ACTIVE", index=True)
    last_heartbeat: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    system_info: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, index=True)

    # Relationships
    commands: Mapped[List["PreventionCommand"]] = relationship(
        "PreventionCommand", back_populates="agent", cascade="all, delete-orphan"
    )
    network_logs: Mapped[List["NetworkLog"]] = relationship(
        "NetworkLog", back_populates="agent"
    )

    __table_args__ = (
        Index("idx_agent_status_active", "status", "is_active"),
    )

    def __repr__(self) -> str:
        return f"<Agent(id={self.id}, uuid={self.agent_uuid}, name={self.name}, status={self.status})>"
