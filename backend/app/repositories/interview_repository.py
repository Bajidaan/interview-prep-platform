"""Interview repository."""

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.interview import Interview
from app.repositories.base import BaseRepository


class InterviewRepository(BaseRepository[Interview]):
    """Repository for Interview model."""

    model = Interview

    async def get_by_user_id(self, user_id: UUID) -> list[Interview]:
        """Get all interviews for a user."""
        result = await self.db.execute(
            select(Interview)
            .where(Interview.user_id == user_id)
            .order_by(Interview.created_at.desc())
        )
        return list(result.scalars().all())

    async def get_in_progress(self, user_id: UUID) -> Interview | None:
        """Get user's in-progress interview if any."""
        result = await self.db.execute(
            select(Interview).where(
                Interview.user_id == user_id,
                Interview.status == "in_progress",
            )
        )
        return result.scalar_one_or_none()
