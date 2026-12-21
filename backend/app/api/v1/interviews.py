"""Interview session endpoints."""

from uuid import UUID

from fastapi import APIRouter, status

from app.api.deps import CurrentUser, DbSession
from app.core.exceptions import InterviewNotFoundError
from app.models.interview import Interview
from app.models.user import User
from app.repositories.interview_repository import InterviewRepository
from app.schemas.interview import InterviewCreate, InterviewResponse, InterviewUpdate

router = APIRouter()


async def _get_owned(repo: InterviewRepository, interview_id: UUID, user: User) -> Interview:
    """Return the user's interview, or 404 without revealing that it exists."""
    interview = await repo.get_for_user(interview_id, user.id)
    if interview is None:
        raise InterviewNotFoundError(interview_id)
    return interview


@router.get("", response_model=list[InterviewResponse])
async def list_interviews(current_user: CurrentUser, db: DbSession) -> list[InterviewResponse]:
    """List all interviews for current user."""
    interviews = await InterviewRepository(db).get_by_user_id(current_user.id)
    return [InterviewResponse.model_validate(i) for i in interviews]


@router.post("", response_model=InterviewResponse, status_code=status.HTTP_201_CREATED)
async def create_interview(
    data: InterviewCreate, current_user: CurrentUser, db: DbSession
) -> InterviewResponse:
    """Create a new interview session."""
    interview = await InterviewRepository(db).create(
        {"user_id": current_user.id, **data.model_dump()}
    )
    return InterviewResponse.model_validate(interview)


@router.get("/{interview_id}", response_model=InterviewResponse)
async def get_interview(
    interview_id: UUID, current_user: CurrentUser, db: DbSession
) -> InterviewResponse:
    """Get interview by ID."""
    interview = await _get_owned(InterviewRepository(db), interview_id, current_user)
    return InterviewResponse.model_validate(interview)


@router.patch("/{interview_id}", response_model=InterviewResponse)
async def update_interview(
    interview_id: UUID, updates: InterviewUpdate, current_user: CurrentUser, db: DbSession
) -> InterviewResponse:
    """Update an interview's title or notes."""
    repo = InterviewRepository(db)
    interview = await _get_owned(repo, interview_id, current_user)
    changes = updates.model_dump(exclude_unset=True)
    if changes.get("title", "") is None:
        del changes["title"]  # title is required, so null means "leave unchanged"
    updated = await repo.update(db_obj=interview, obj_in=changes)
    return InterviewResponse.model_validate(updated)


@router.delete("/{interview_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_interview(interview_id: UUID, current_user: CurrentUser, db: DbSession) -> None:
    """Delete interview."""
    repo = InterviewRepository(db)
    await repo.delete(db_obj=await _get_owned(repo, interview_id, current_user))
