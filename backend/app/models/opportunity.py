from datetime import datetime
from typing import Any, Dict, List, Optional

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Index, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.user import _utcnow, _uuid


class Opportunity(Base):
    __tablename__ = "opportunities"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    company_name: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    job_role: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    opportunity_type: Mapped[str] = mapped_column(String(50), default="unknown", nullable=False, index=True)
    job_description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    eligible_branches: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    eligible_batches: Mapped[List[int]] = mapped_column(JSON, default=list, nullable=False)
    min_cgpa: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    max_active_backlogs: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    backlog_requirement_text: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    required_skills: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)

    location: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    salary_or_stipend: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    application_deadline: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True, index=True)
    application_link: Mapped[Optional[str]] = mapped_column(String(1000), nullable=True)
    canonical_url: Mapped[Optional[str]] = mapped_column(String(1000), nullable=True, index=True)

    # AI Extraction & Admin Quality Metadata
    extraction_confidence: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    extraction_mode: Mapped[str] = mapped_column(String(50), default="claude", nullable=False)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    uncertain_fields: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    extraction_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Deduplication & Conflict Flags
    has_deadline_conflict: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    conflicting_deadlines: Mapped[List[Dict[str, Any]]] = mapped_column(JSON, default=list, nullable=False)
    needs_admin_review: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    is_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_archived: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    duplicate_of_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("opportunities.id", ondelete="SET NULL"), nullable=True
    )

    created_by_user_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False
    )

    sources = relationship("OpportunitySource", back_populates="opportunity", cascade="all, delete-orphan")
    eligibility_results = relationship(
        "EligibilityResult", back_populates="opportunity", cascade="all, delete-orphan"
    )
    applications = relationship("Application", back_populates="opportunity", cascade="all, delete-orphan")
    saved_by = relationship("SavedOpportunity", back_populates="opportunity", cascade="all, delete-orphan")
    reminders = relationship("Reminder", back_populates="opportunity", cascade="all, delete-orphan")

    __table_args__ = (
        Index("ix_opportunities_company_role", "company_name", "job_role"),
        Index("ix_opportunities_deadline_archived", "application_deadline", "is_archived"),
    )


class OpportunitySource(Base):
    __tablename__ = "opportunity_sources"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    opportunity_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("opportunities.id", ondelete="CASCADE"), nullable=False, index=True
    )
    submitted_by_user_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    source_type: Mapped[str] = mapped_column(
        String(50), nullable=False, index=True
    )  # telegram | gmail | web_text | web_url | linkedin | demo
    source_identifier: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    source_label: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    raw_content: Mapped[str] = mapped_column(Text, nullable=False)
    raw_hash: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    extracted_payload: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    detected_deadline: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    is_private: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    opportunity = relationship("Opportunity", back_populates="sources")
