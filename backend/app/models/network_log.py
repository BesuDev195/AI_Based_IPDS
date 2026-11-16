"""SQLAlchemy model for storing processed network traffic logs.
"""

from typing import Optional
from sqlalchemy import String, Integer, Float, Boolean, JSON, Index, Text, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import Base, TimestampMixin


class NetworkLog(Base, TimestampMixin):
    __tablename__ = "network_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True, autoincrement=True)

    # Optional Reporting Agent ID
    agent_id: Mapped[Optional[int]] = mapped_column(
        Integer,
        ForeignKey("agents.id", ondelete="SET NULL"),
        nullable=True,
        index=True
    )

    # Traffic Flow Identifiers
    source_ip: Mapped[str] = mapped_column(String(45), nullable=False, index=True)
    destination_ip: Mapped[str] = mapped_column(String(45), nullable=False, index=True)
    source_port: Mapped[int] = mapped_column(Integer, nullable=False)
    destination_port: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    protocol: Mapped[str] = mapped_column(String(10), nullable=False, default="TCP")

    # Flow Characteristics / Features
    flow_duration: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    packet_count: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    byte_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    tcp_flags: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)

    # Raw log string (syslog, UFW, or packet summary)
    raw_log: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Raw / Extracted features dictionary for auditability
    raw_features: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)

    # ML Classification Results
    prediction: Mapped[str] = mapped_column(String(50), nullable=False, default="BENIGN", index=True)
    confidence: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    is_attack: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, index=True)

    # Relationships
    alert: Mapped[Optional["Alert"]] = relationship("Alert", back_populates="network_log", uselist=False)
    agent: Mapped[Optional["Agent"]] = relationship("Agent", back_populates="network_logs")

    __table_args__ = (
        Index("idx_netlog_src_created", "source_ip", "created_at"),
    )

    def __repr__(self) -> str:
        return f"<NetworkLog(id={self.id}, src={self.source_ip}:{self.source_port}, pred={self.prediction}, conf={self.confidence:.2f})>"
