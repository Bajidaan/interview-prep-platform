"""AI-generated feedback model."""

import uuid
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, ForeignKey, Integer, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.response import Response


class Feedback(Base):
    """AI-generated feedback for a response."""

    __tablename__ = "feedback"
    __table_args__ = (
        CheckConstraint("overall_score >= 0 AND overall_score <= 100", name="check_overall_score_range"),
        CheckConstraint("content_score >= 0 AND content_score <= 100", name="check_content_score_range"),
        CheckConstraint("communication_score >= 0 AND communication_score <= 100", name="check_communication_score_range"),
        CheckConstraint("structure_score >= 0 AND structure_score <= 100", name="check_structure_score_range"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    response_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("responses.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )
    overall_score: Mapped[int] = mapped_column(Integer, nullable=False)  # 0-100
    content_score: Mapped[int] = mapped_column(Integer, nullable=False)
    communication_score: Mapped[int] = mapped_column(Integer, nullable=False)
    structure_score: Mapped[int] = mapped_column(Integer, nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    strengths: Mapped[dict] = mapped_column(JSONB, default=list)
    improvements: Mapped[dict] = mapped_column(JSONB, default=list)
    detailed_feedback: Mapped[str | None] = mapped_column(Text, nullable=True)
    ideal_answer_comparison: Mapped[str | None] = mapped_column(Text, nullable=True)
    llm_provider: Mapped[str | None] = mapped_column(Text, nullable=True)  # Track which LLM was used

    # Relationships
    response: Mapped["Response"] = relationship("Response", back_populates="feedback")
