"""Feedback endpoints."""

from uuid import UUID

from fastapi import APIRouter

from app.api.deps import CurrentUser, DbSession
from app.schemas.feedback import FeedbackResponse
from app.repositories.feedback_repository import FeedbackRepository

router = APIRouter()


@router.get("/interview/{interview_id}", response_model=list[FeedbackResponse])
async def get_interview_feedback(
    interview_id: UUID,
    current_user: CurrentUser,
    db: DbSession,
) -> list[FeedbackResponse]:
    """Get all feedback for an interview."""
    # TODO: Implement feedback retrieval
    return []


@router.get("/response/{response_id}", response_model=FeedbackResponse)
async def get_response_feedback(
    response_id: UUID,
    current_user: CurrentUser,
    db: DbSession,
) -> FeedbackResponse:
    """Get feedback for a specific response."""
    # TODO: Implement single feedback retrieval
    pass
