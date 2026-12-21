"""Record of every job given to the AI."""

import uuid
from enum import Enum

from sqlalchemy import Boolean, ForeignKey, Index, String, false
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class AIJob(str, Enum):
    """What the AI was asked to do."""

    QUESTIONS = "questions"
    SCORING = "scoring"


class AIUsage(Base):
    """One job given to the AI. Usage limits count these rows.

    Rows stay when the interview or the user is deleted. Otherwise deleting
    would be a way around the limits.
    """

    __tablename__ = "ai_usage"
    __table_args__ = (
        Index("ix_ai_usage_job_created", "job", "created_at"),
        Index("ix_ai_usage_user_created", "user_id", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    job: Mapped[str] = mapped_column(String(20), nullable=False)
    failed: Mapped[bool] = mapped_column(
        Boolean, default=False, server_default=false(), nullable=False
    )
