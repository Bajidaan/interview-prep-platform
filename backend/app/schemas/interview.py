"""Interview schemas."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.models.interview import InterviewType


class InterviewBase(BaseModel):
    """Base interview schema."""

    model_config = ConfigDict(use_enum_values=True, validate_default=True)

    title: str = Field(min_length=1, max_length=255)
    interview_type: InterviewType = InterviewType.MIXED
    target_role: str | None = Field(None, max_length=255)
    target_company: str | None = Field(None, max_length=255)
    difficulty_level: int = Field(5, ge=1, le=10)


class InterviewCreate(InterviewBase):
    """Interview creation schema."""


class InterviewUpdate(BaseModel):
    """Fields a user may edit. Status and score are set by the server only."""

    title: str | None = Field(None, min_length=1, max_length=255)
    notes: str | None = None


class InterviewResponse(InterviewBase):
    """Interview response schema."""

    model_config = ConfigDict(from_attributes=True, use_enum_values=True)

    id: UUID
    user_id: UUID
    status: str
    total_duration_seconds: int
    overall_score: int | None = None
    notes: str | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None
    created_at: datetime
