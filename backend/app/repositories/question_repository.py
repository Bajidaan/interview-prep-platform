"""Question repository."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.question import Question
from app.repositories.base import BaseRepository


class QuestionRepository(BaseRepository[Question]):
    """Repository for Question model."""

    model = Question

    async def get_all(
        self,
        category: str | None = None,
        difficulty: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[Question]:
        """Get questions with optional filtering."""
        query = select(Question).where(Question.is_active == True)

        if category:
            query = query.where(Question.category == category)
        if difficulty:
            query = query.where(Question.difficulty == difficulty)

        query = query.offset(offset).limit(limit)
        result = await self.db.execute(query)
        return list(result.scalars().all())

    async def get_random(
        self,
        category: str | None = None,
        difficulty: str | None = None,
        count: int = 5,
        exclude_ids: list | None = None,
    ) -> list[Question]:
        """Get random questions for an interview."""
        from sqlalchemy.sql.expression import func

        query = select(Question).where(Question.is_active == True)

        if category:
            query = query.where(Question.category == category)
        if difficulty:
            query = query.where(Question.difficulty == difficulty)
        if exclude_ids:
            query = query.where(~Question.id.in_(exclude_ids))

        query = query.order_by(func.random()).limit(count)
        result = await self.db.execute(query)
        return list(result.scalars().all())
