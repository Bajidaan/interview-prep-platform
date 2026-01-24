"""Interview session endpoints."""

from uuid import UUID

from fastapi import APIRouter, HTTPException, status

from app.api.deps import CurrentUser, DbSession
from app.schemas.interview import InterviewCreate, InterviewResponse, InterviewUpdate
from app.repositories.interview_repository import InterviewRepository

router = APIRouter()


@router.get("/", response_model=list[InterviewResponse])
async def list_interviews(current_user: CurrentUser, db: DbSession) -> list[InterviewResponse]:
    """List all interviews for current user."""
    interview_repo = InterviewRepository(db)
    interviews = await interview_repo.get_by_user_id(current_user.id)
    return [InterviewResponse.model_validate(i) for i in interviews]


@router.post("/", response_model=InterviewResponse, status_code=status.HTTP_201_CREATED)
async def create_interview(
    data: InterviewCreate,
    current_user: CurrentUser,
    db: DbSession,
) -> InterviewResponse:
    """Create a new interview session."""
    interview_repo = InterviewRepository(db)
    interview = await interview_repo.create(user_id=current_user.id, **data.model_dump())
    return InterviewResponse.model_validate(interview)


@router.get("/{interview_id}", response_model=InterviewResponse)
async def get_interview(
    interview_id: UUID,
    current_user: CurrentUser,
    db: DbSession,
) -> InterviewResponse:
    """Get interview by ID."""
    interview_repo = InterviewRepository(db)
    interview = await interview_repo.get_by_id(interview_id)

    if not interview or interview.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Interview not found",
        )

    return InterviewResponse.model_validate(interview)


@router.patch("/{interview_id}", response_model=InterviewResponse)
async def update_interview(
    interview_id: UUID,
    updates: InterviewUpdate,
    current_user: CurrentUser,
    db: DbSession,
) -> InterviewResponse:
    """Update interview."""
    interview_repo = InterviewRepository(db)
    interview = await interview_repo.get_by_id(interview_id)

    if not interview or interview.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Interview not found",
        )

    updated = await interview_repo.update(interview_id, updates.model_dump(exclude_unset=True))
    return InterviewResponse.model_validate(updated)


@router.delete("/{interview_id}")
async def delete_interview(
    interview_id: UUID,
    current_user: CurrentUser,
    db: DbSession,
) -> dict:
    """Delete interview."""
    interview_repo = InterviewRepository(db)
    interview = await interview_repo.get_by_id(interview_id)

    if not interview or interview.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Interview not found",
        )

    await interview_repo.delete(interview_id)
    return {"message": "Interview deleted successfully"}
