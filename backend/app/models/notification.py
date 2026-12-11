from datetime import datetime
from typing import Optional

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.user import _utcnow, _uuid


class Reminder(Base):
    __tablename__ = "reminders"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    opportunity_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("opportunities.id", ondelete="CASCADE"), nullable=False, index=True
    )
    # 48h | 6h | custom
    reminder_type: Mapped[str] = mapped_column(String(32), nullable=False)
    trigger_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    # pending | sent | cancelled | skipped
    status: Mapped[str] = mapped_column(String(32), default="pending", nullable=False, index=True)
    custom_note: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    dedup_key: Mapped[str] = mapped_column(String(128), nullable=False)
    sent_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    user = relationship("User", back_populates="reminders")
    opportunity = relationship("Opportunity", back_populates="reminders")

    __table_args__ = (
        UniqueConstraint("dedup_key", name="uq_reminder_dedup_key"),
        Index("ix_reminders_status_trigger", "status", "trigger_at"),
    )


class Notification(Base):
    __tablename__ = "notifications"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    opportunity_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("opportunities.id", ondelete="SET NULL"), nullable=True
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    # web | telegram | email
    channel: Mapped[str] = mapped_column(String(32), default="web", nullable=False)
    # deadline_reminder | new_opportunity | conflict_alert | system
    category: Mapped[str] = mapped_column(String(40), default="deadline_reminder", nullable=False)
    is_read: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    delivery_status: Mapped[str] = mapped_column(String(32), default="delivered", nullable=False)
    dedup_key: Mapped[Optional[str]] = mapped_column(String(128), nullable=True, unique=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False, index=True)

    user = relationship("User", back_populates="notifications")
