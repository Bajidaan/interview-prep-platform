"""Question repository."""

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.question import Question
from app.repositories.base import BaseRepository
from app.schemas.question import QuestionCreate


class QuestionRepository(BaseRepository[Question, QuestionCreate, QuestionCreate]):
    """Repository for the shared question bank. Tailored questions are never returned."""

    def __init__(self, session: AsyncSession):
        super().__init__(Question, session)

    async def get_from_bank(self, question_id: UUID) -> Question | None:
        """Get a question unless it belongs to someone's interview."""
        result = await self.session.execute(
            select(Question).where(Question.id == question_id, Question.interview_id.is_(None))
        )
        return result.scalar_one_or_none()

    async def search(
        self,
        category: str | None = None,
        difficulty: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[Question]:
        """Get active questions with optional filtering, oldest first."""
        query = select(Question).where(
            Question.is_active.is_(True), Question.interview_id.is_(None)
        )
        if category:
            query = query.where(Question.category == category)
        if difficulty:
            query = query.where(Question.difficulty == difficulty)
        query = query.order_by(Question.created_at, Question.id).offset(offset).limit(limit)
        result = await self.session.execute(query)
        return list(result.scalars().all())
