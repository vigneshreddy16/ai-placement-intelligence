from datetime import datetime
from typing import Any, Dict, List

from sqlalchemy import DateTime, Float, ForeignKey, JSON, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.user import _utcnow, _uuid


class EligibilityResult(Base):
    __tablename__ = "eligibility_results"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    opportunity_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("opportunities.id", ondelete="CASCADE"), nullable=False, index=True
    )
    # Eligible | Not Eligible | Needs Verification | Insufficient Information | Deadline Passed
    status: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    match_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    reasons: Mapped[List[Dict[str, Any]]] = mapped_column(JSON, default=list, nullable=False)
    summary: Mapped[str] = mapped_column(String(500), nullable=False)
    evaluated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    user = relationship("User", back_populates="eligibility_results")
    opportunity = relationship("Opportunity", back_populates="eligibility_results")

    __table_args__ = (UniqueConstraint("user_id", "opportunity_id", name="uq_eligibility_user_opportunity"),)
