"""Interview endpoints."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, status

from app.api.deps import CurrentUser, DbSession
from app.repositories.interview_repository import InterviewRepository
from app.schemas.interview import (
    Allowance,
    AnswerSave,
    InterviewCreate,
    InterviewDetail,
    InterviewResponse,
    InterviewUpdate,
)
from app.services.ai import BaseLLMProvider, get_llm_provider
from app.services.interview_service import InterviewService

router = APIRouter()


def get_service(current_user: CurrentUser, db: DbSession) -> InterviewService:
    """Interview workflow for the logged-in user."""
    return InterviewService(db, current_user.id)


Service = Annotated[InterviewService, Depends(get_service)]
AIProvider = Annotated[BaseLLMProvider, Depends(get_llm_provider)]


@router.get("", response_model=list[InterviewResponse])
async def list_interviews(current_user: CurrentUser, db: DbSession) -> list[InterviewResponse]:
    """List the user's interviews, newest first."""
    interviews = await InterviewRepository(db).get_by_user_id(current_user.id)
    return [InterviewResponse.model_validate(i) for i in interviews]


@router.post("", response_model=InterviewDetail, status_code=status.HTTP_201_CREATED)
async def create_interview(
    data: InterviewCreate, service: Service, provider: AIProvider
) -> InterviewDetail:
    """Create an interview with AI-written questions. Can take up to a minute."""
    return InterviewDetail.build(await service.create(data, provider))


@router.get("/allowance", response_model=Allowance)
async def get_allowance(service: Service) -> Allowance:
    """Tell how many more interviews the user can set up now."""
    remaining, reason = await service.limits.interviews_left()
    return Allowance(remaining=remaining, reason=reason)


@router.get("/{interview_id}", response_model=InterviewDetail)
async def get_interview(interview_id: UUID, service: Service) -> InterviewDetail:
    """Get an interview with its questions, answers and feedback."""
    return InterviewDetail.build(await service.get(interview_id))


@router.put("/{interview_id}/questions/{question_id}/answer", response_model=InterviewDetail)
async def save_answer(
    interview_id: UUID, question_id: UUID, data: AnswerSave, service: Service
) -> InterviewDetail:
    """Save or replace the answer to one question."""
    return InterviewDetail.build(await service.save_answer(interview_id, question_id, data))


@router.post("/{interview_id}/complete", response_model=InterviewDetail)
async def complete_interview(
    interview_id: UUID, service: Service, provider: AIProvider
) -> InterviewDetail:
    """Finish the interview and score it. Skipped questions count as 0."""
    return InterviewDetail.build(await service.complete(interview_id, provider))


@router.patch("/{interview_id}", response_model=InterviewDetail)
async def update_interview(
    interview_id: UUID, updates: InterviewUpdate, service: Service
) -> InterviewDetail:
    """Update an interview's title or notes."""
    changes = updates.model_dump(exclude_unset=True)
    if changes.get("title", "") is None:
        del changes["title"]  # title is required, so null means "leave unchanged"
    await service.repo.update(db_obj=await service.get(interview_id), obj_in=changes)
    return InterviewDetail.build(await service.get(interview_id))


@router.delete("/{interview_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_interview(interview_id: UUID, service: Service) -> None:
    """Delete an interview with its questions, answers and feedback."""
    await service.repo.delete(db_obj=await service.get(interview_id))
