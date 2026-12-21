"""Interview repository."""

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.interview import Interview
from app.models.response import Response
from app.repositories.base import BaseRepository
from app.schemas.interview import InterviewCreate, InterviewUpdate


class InterviewRepository(BaseRepository[Interview, InterviewCreate, InterviewUpdate]):
    """Repository for Interview model."""

    def __init__(self, session: AsyncSession):
        super().__init__(Interview, session)

    async def get_by_user_id(self, user_id: UUID) -> list[Interview]:
        """Get all interviews for a user, newest first."""
        result = await self.session.execute(
            select(Interview)
            .where(Interview.user_id == user_id)
            .order_by(Interview.created_at.desc())
        )
        return list(result.scalars().all())

    async def get_for_user(self, interview_id: UUID, user_id: UUID) -> Interview | None:
        """Get an interview only if it belongs to the given user."""
        return await self.get_by(id=interview_id, user_id=user_id)

    async def get_detail(self, interview_id: UUID, user_id: UUID) -> Interview | None:
        """Get a user's interview with its questions, answers and feedback, freshly read."""
        responses = selectinload(Interview.responses)
        result = await self.session.execute(
            select(Interview)
            .where(Interview.id == interview_id, Interview.user_id == user_id)
            .options(responses.selectinload(Response.question))
            .options(responses.selectinload(Response.feedback))
            .execution_options(populate_existing=True)
        )
        return result.scalar_one_or_none()

    async def lock_for_user(self, interview_id: UUID, user_id: UUID) -> Interview | None:
        """Get a user's interview and block other changes to it until the next commit."""
        result = await self.session.execute(
            select(Interview)
            .where(Interview.id == interview_id, Interview.user_id == user_id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        return result.scalar_one_or_none()
