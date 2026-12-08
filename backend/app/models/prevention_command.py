"""SQLAlchemy model for Prevention Commands dispatched to Target Server IPDS Agents.
"""

from datetime import datetime
from typing import Optional
from sqlalchemy import String, Integer, DateTime, Text, ForeignKey, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import Base, TimestampMixin, utc_now


class PreventionCommand(Base, TimestampMixin):
    __tablename__ = "prevention_commands"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True, autoincrement=True)

    # Optional Agent ID (None = applies to all agents / broadcast)
    agent_id: Mapped[Optional[int]] = mapped_column(
        Integer,
        ForeignKey("agents.id", ondelete="CASCADE"),
        nullable=True,
        index=True
    )

    # Mitigation Target
    target_ip: Mapped[str] = mapped_column(String(45), nullable=False, index=True)
    action: Mapped[str] = mapped_column(String(30), nullable=False, default="BLOCK", index=True)
    
    # Exact firewall command for the target server IPDS agent to execute
    # e.g., iptables -I INPUT -s 198.51.100.42 -j DROP -m comment --comment 'AI-IPDS-BLOCK'
    rule_command: Mapped[str] = mapped_column(Text, nullable=False)

    # Lifecycle Status: PENDING -> SENT -> EXECUTED / FAILED / EXPIRED
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="PENDING", index=True)

    # Associated incident alert (if triggered automatically)
    alert_id: Mapped[Optional[int]] = mapped_column(
        Integer,
        ForeignKey("alerts.id", ondelete="SET NULL"),
        nullable=True,
        index=True
    )

    # Timestamps
    sent_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    executed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    expires_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    # Execution telemetry
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    retry_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    # Relationships
    agent: Mapped[Optional["Agent"]] = relationship("Agent", back_populates="commands")
    alert: Mapped[Optional["Alert"]] = relationship("Alert")

    __table_args__ = (
        Index("idx_prev_cmd_agent_status", "agent_id", "status"),
        Index("idx_prev_cmd_status_created", "status", "created_at"),
    )

    def __repr__(self) -> str:
        return f"<PreventionCommand(id={self.id}, action={self.action}, target={self.target_ip}, status={self.status})>"
