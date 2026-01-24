"""User response model."""

import uuid
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, ForeignKey, Index, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.interview import Interview
    from app.models.question import Question
    from app.models.feedback import Feedback


class Response(Base):
    """User response to a question model."""

    __tablename__ = "responses"
    __table_args__ = (
        CheckConstraint("duration_seconds >= 0", name="check_response_duration_positive"),
        Index("ix_response_interview_order", "interview_id", "order_index"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    interview_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("interviews.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    question_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("questions.id"),
        nullable=False,
    )
    transcript: Mapped[str | None] = mapped_column(Text, nullable=True)
    audio_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    video_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    duration_seconds: Mapped[int] = mapped_column(Integer, default=0)
    order_index: Mapped[int] = mapped_column(Integer, default=0)

    # Relationships
    interview: Mapped["Interview"] = relationship("Interview", back_populates="responses")
    question: Mapped["Question"] = relationship("Question")
    feedback: Mapped["Feedback | None"] = relationship(
        "Feedback",
        back_populates="response",
        uselist=False,
        cascade="all, delete-orphan",
    )
