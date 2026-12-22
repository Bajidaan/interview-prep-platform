"""Interview schemas."""

from datetime import datetime
from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from app.models.interview import Interview, InterviewStatus, InterviewType
from app.models.response import Response
from app.schemas.feedback import FeedbackResponse

ShortText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=255)]


class InterviewCreate(BaseModel):
    """What the user tells us about the job."""

    model_config = ConfigDict(use_enum_values=True, validate_default=True)

    target_role: ShortText
    job_description: Annotated[
        str, StringConstraints(strip_whitespace=True, max_length=20_000)
    ] | None = None
    target_company: ShortText | None = None
    title: ShortText | None = Field(None, description="Defaults to the role and company")
    interview_type: InterviewType = InterviewType.MIXED
    difficulty_level: int = Field(5, ge=1, le=10)


class InterviewUpdate(BaseModel):
    """Fields a user may edit. Status and score are set by the server only."""

    title: ShortText | None = None
    notes: str | None = Field(None, max_length=10_000)


class AnswerSave(BaseModel):
    """The user's answer to one question. Empty text clears it."""

    answer: Annotated[str, StringConstraints(strip_whitespace=True, max_length=10_000)]
    duration_seconds: int = Field(0, ge=0, le=86_400)


class InterviewResponse(BaseModel):
    """An interview as shown in the history list."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    interview_type: str
    status: str
    target_role: str | None = None
    target_company: str | None = None
    difficulty_level: int
    total_duration_seconds: int
    overall_score: int | None = None
    notes: str | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None
    created_at: datetime


class InterviewQuestion(BaseModel):
    """One question with the user's answer and, once scored, the feedback."""

    id: UUID
    number: int
    text: str
    category: str
    answer: str | None = None
    duration_seconds: int
    key_points: list[str] | None = Field(None, description="Hidden until the interview is scored")
    feedback: FeedbackResponse | None = None

    @classmethod
    def build(cls, response: Response, completed: bool) -> "InterviewQuestion":
        """Combine a stored response with its question."""
        points = response.question.ideal_answer_points
        return cls(
            id=response.id,
            number=response.order_index,
            text=response.question.text,
            category=response.question.category,
            answer=response.transcript,
            duration_seconds=response.duration_seconds,
            key_points=points.splitlines() if completed and points else None,
            feedback=(
                FeedbackResponse.model_validate(response.feedback) if response.feedback else None
            ),
        )


class InterviewDetail(InterviewResponse):
    """An interview with everything needed to take it or review it."""

    job_description: str | None = None
    questions: list[InterviewQuestion]

    @classmethod
    def build(cls, interview: Interview) -> "InterviewDetail":
        """Combine an interview loaded by `InterviewRepository.get_detail` with its questions."""
        completed = interview.status == InterviewStatus.COMPLETED.value
        return cls(
            **InterviewResponse.model_validate(interview).model_dump(),
            job_description=interview.job_description,
            questions=[InterviewQuestion.build(r, completed) for r in interview.responses],
        )


class Allowance(BaseModel):
    """How many more interviews the user can set up now."""

    remaining: int
    reason: str | None = None  # set when nothing remains
