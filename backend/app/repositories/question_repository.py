"""Question repository."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.question import Question
from app.repositories.base import BaseRepository
from app.schemas.question import QuestionCreate


class QuestionRepository(BaseRepository[Question, QuestionCreate, QuestionCreate]):
    """Repository for Question model."""

    def __init__(self, session: AsyncSession):
        super().__init__(Question, session)

    async def search(
        self,
        category: str | None = None,
        difficulty: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[Question]:
        """Get active questions with optional filtering, oldest first."""
        query = select(Question).where(Question.is_active.is_(True))
        if category:
            query = query.where(Question.category == category)
        if difficulty:
            query = query.where(Question.difficulty == difficulty)
        query = query.order_by(Question.created_at, Question.id).offset(offset).limit(limit)
        result = await self.session.execute(query)
        return list(result.scalars().all())
