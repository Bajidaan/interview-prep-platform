"""Question model."""

import uuid
from enum import Enum

from sqlalchemy import Boolean, CheckConstraint, ForeignKey, Index, Integer, String, Text
from sqlalchemy.dialects.postgresql import ARRAY, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class QuestionCategory(str, Enum):
    """Question category enum."""

    BEHAVIORAL = "behavioral"
    TECHNICAL = "technical"
    SYSTEM_DESIGN = "system_design"
    CODING = "coding"
    SITUATIONAL = "situational"


class QuestionDifficulty(str, Enum):
    """Question difficulty enum."""

    EASY = "easy"
    MEDIUM = "medium"
    HARD = "hard"


class Question(Base):
    """Question bank model."""

    __tablename__ = "questions"
    __table_args__ = (
        CheckConstraint("expected_duration_seconds > 0", name="check_expected_duration_positive"),
        CheckConstraint("times_asked >= 0", name="check_times_asked_positive"),
        CheckConstraint("average_score IS NULL OR (average_score >= 0 AND average_score <= 100)", name="check_question_score_range"),
        Index("ix_question_category_difficulty", "category", "difficulty"),
        Index("ix_question_active_category", "is_active", "category"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    # Set for questions written for one interview: private to it, and not in the question bank
    interview_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("interviews.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    text: Mapped[str] = mapped_column(Text, nullable=False)
    category: Mapped[str] = mapped_column(String(50), index=True, nullable=False)
    difficulty: Mapped[str] = mapped_column(String(20), index=True, nullable=False)
    expected_duration_seconds: Mapped[int] = mapped_column(Integer, default=180)
    tags: Mapped[list[str] | None] = mapped_column(ARRAY(String), nullable=True)
    ideal_answer_points: Mapped[str | None] = mapped_column(Text, nullable=True)
    follow_up_questions: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    times_asked: Mapped[int] = mapped_column(Integer, default=0)
    average_score: Mapped[int | None] = mapped_column(Integer, nullable=True)
