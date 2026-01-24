"""Feedback schemas."""

from uuid import UUID

from pydantic import BaseModel, ConfigDict


class FeedbackResponse(BaseModel):
    """Feedback response schema."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    response_id: UUID
    overall_score: int
    content_score: int
    communication_score: int
    structure_score: int
    summary: str
    strengths: list[str]
    improvements: list[str]
    detailed_feedback: str | None = None
    llm_provider: str | None = None
