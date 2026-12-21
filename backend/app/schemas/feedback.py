"""Feedback schemas."""

from pydantic import BaseModel, ConfigDict, Field


class FeedbackResponse(BaseModel):
    """Scores (0-100) and advice for one answer."""

    model_config = ConfigDict(from_attributes=True)

    overall_score: int
    content_score: int
    communication_score: int
    structure_score: int
    summary: str
    strengths: list[str]
    improvements: list[str]
    example_answer: str | None = Field(None, validation_alias="ideal_answer_comparison")
    llm_provider: str | None = None
