"""Question schemas."""

from uuid import UUID

from pydantic import BaseModel, ConfigDict


class QuestionBase(BaseModel):
    """Base question schema."""

    text: str
    category: str
    difficulty: str
    expected_duration_seconds: int = 180
    tags: list[str] | None = None


class QuestionCreate(QuestionBase):
    """Question creation schema."""

    ideal_answer_points: str | None = None
    follow_up_questions: str | None = None


class QuestionResponse(QuestionBase):
    """Question response schema."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    is_active: bool
    times_asked: int
    average_score: int | None = None
