"""Interview session model."""

import uuid
from datetime import datetime
from enum import Enum
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.response import Response
    from app.models.user import User


class InterviewStatus(str, Enum):
    """Interview status enum."""

    SCHEDULED = "scheduled"
    IN_PROGRESS = "in_progress"
    EVALUATING = "evaluating"  # the AI is scoring the answers
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class InterviewType(str, Enum):
    """Interview type enum."""

    BEHAVIORAL = "behavioral"
    TECHNICAL = "technical"
    SYSTEM_DESIGN = "system_design"
    MIXED = "mixed"


class Interview(Base):
    """Interview session model."""

    __tablename__ = "interviews"
    __table_args__ = (
        CheckConstraint("difficulty_level >= 1 AND difficulty_level <= 10", name="check_difficulty_range"),
        CheckConstraint("overall_score IS NULL OR (overall_score >= 0 AND overall_score <= 100)", name="check_interview_score_range"),
        CheckConstraint("total_duration_seconds >= 0", name="check_duration_positive"),
        Index("ix_interview_user_status", "user_id", "status"),
        Index("ix_interview_user_created", "user_id", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    interview_type: Mapped[str] = mapped_column(String(50), default=InterviewType.MIXED.value)
    status: Mapped[str] = mapped_column(String(50), default=InterviewStatus.SCHEDULED.value)
    target_role: Mapped[str | None] = mapped_column(String(255), nullable=True)
    target_company: Mapped[str | None] = mapped_column(String(255), nullable=True)
    job_description: Mapped[str | None] = mapped_column(Text, nullable=True)
    difficulty_level: Mapped[int] = mapped_column(Integer, default=5)  # 1-10
    total_duration_seconds: Mapped[int] = mapped_column(Integer, default=0)
    overall_score: Mapped[int | None] = mapped_column(Integer, nullable=True)  # 0-100
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    # Relationships
    user: Mapped["User"] = relationship("User", back_populates="interviews")
    responses: Mapped[list["Response"]] = relationship(
        "Response",
        back_populates="interview",
        order_by="Response.order_index",
        cascade="all, delete-orphan",
    )
