"""Interview schemas."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class InterviewBase(BaseModel):
    """Base interview schema."""

    title: str
    interview_type: str = "mixed"
    target_role: str | None = None
    target_company: str | None = None
    difficulty_level: int = 5


class InterviewCreate(InterviewBase):
    """Interview creation schema."""

    pass


class InterviewUpdate(BaseModel):
    """Interview update schema."""

    title: str | None = None
    status: str | None = None
    notes: str | None = None
    overall_score: int | None = None


class InterviewResponse(InterviewBase):
    """Interview response schema."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    status: str
    total_duration_seconds: int
    overall_score: int | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None
    created_at: datetime
