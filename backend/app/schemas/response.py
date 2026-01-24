"""Response schemas."""

from uuid import UUID

from pydantic import BaseModel, ConfigDict


class ResponseCreate(BaseModel):
    """Response creation schema."""

    question_id: UUID
    transcript: str | None = None
    audio_url: str | None = None
    video_url: str | None = None
    duration_seconds: int = 0


class ResponseResponse(BaseModel):
    """Response response schema."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    interview_id: UUID
    question_id: UUID
    transcript: str | None = None
    audio_url: str | None = None
    video_url: str | None = None
    duration_seconds: int
    order_index: int
