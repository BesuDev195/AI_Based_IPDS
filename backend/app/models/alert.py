"""SQLAlchemy model for Security Incident Alerts.
"""

from typing import Optional
from sqlalchemy import String, Integer, Float, Boolean, ForeignKey, Index, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import Base, TimestampMixin


class Alert(Base, TimestampMixin):
    __tablename__ = "alerts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True, autoincrement=True)

    # Reference to original network event
    network_log_id: Mapped[Optional[int]] = mapped_column(
        Integer,
        ForeignKey("network_logs.id", ondelete="SET NULL"),
        nullable=True,
        index=True
    )

    # Alert details
    source_ip: Mapped[str] = mapped_column(String(45), nullable=False, index=True)
    destination_ip: Mapped[str] = mapped_column(String(45), nullable=False)
    attack_type: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    severity: Mapped[str] = mapped_column(String(20), nullable=False, default="HIGH", index=True)
    confidence: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)

    # Action and Resolution status
    action_taken: Mapped[str] = mapped_column(String(30), nullable=False, default="ALERT_ONLY")
    is_resolved: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, index=True)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Relationships
    network_log: Mapped[Optional["NetworkLog"]] = relationship("NetworkLog", back_populates="alert")

    __table_args__ = (
        Index("idx_alert_type_severity", "attack_type", "severity"),
    )

    def __repr__(self) -> str:
        return f"<Alert(id={self.id}, src={self.source_ip}, type={self.attack_type}, severity={self.severity})>"
