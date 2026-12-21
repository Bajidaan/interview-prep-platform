"""Limits on AI use, so that nobody can run up the bill.

All limits count the last 24 hours:
- a user can set up INTERVIEWS_PER_USER_PER_DAY interviews; failed attempts don't count
- a user gets a few times as many attempts, failed ones included, because those can cost money too
- all users together get AI_JOBS_PER_DAY of each job, which caps the total cost
"""

import math
from datetime import UTC, datetime, timedelta
from uuid import UUID

from sqlalchemy import ColumnElement, func, select, text, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.exceptions import RateLimitError
from app.models.ai_usage import AIJob, AIUsage

WINDOW = timedelta(hours=24)
ATTEMPTS_PER_INTERVIEW = 3
# Any fixed number: makes requests take turns, so that two at once can't both take the last place
LOCK_ID = 4_201_337


class UsageLimits:
    """Checks and records one user's AI use."""

    def __init__(self, session: AsyncSession, user_id: UUID):
        self.session = session
        self.user_id = user_id

    async def reserve(self, job: AIJob) -> UUID:
        """Count a job before it starts, or raise RateLimitError. Commits."""
        await self.session.execute(text("SELECT pg_advisory_xact_lock(:id)"), {"id": LOCK_ID})
        problem = await self._problem(job)
        if problem:
            raise problem
        usage = AIUsage(user_id=self.user_id, job=job.value)
        self.session.add(usage)
        await self.session.commit()
        return usage.id

    async def mark_failed(self, usage_id: UUID) -> None:
        """Give the user their interview back after a failure. Commits."""
        await self.session.rollback()
        await self.session.execute(
            update(AIUsage).where(AIUsage.id == usage_id).values(failed=True)
        )
        await self.session.commit()

    async def interviews_left(self) -> tuple[int, str | None]:
        """How many interviews the user can still set up, and why if that is none."""
        problem = await self._problem(AIJob.QUESTIONS)
        if problem:
            return 0, problem.message
        used = await self._count(*self._own(AIJob.QUESTIONS), AIUsage.failed.is_(False))
        return settings.INTERVIEWS_PER_USER_PER_DAY - used, None

    async def _problem(self, job: AIJob) -> RateLimitError | None:
        per_day = settings.INTERVIEWS_PER_USER_PER_DAY
        own = self._own(job)
        if job is AIJob.QUESTIONS:
            wait = await self._wait(per_day, *own, AIUsage.failed.is_(False))
            if wait:
                return _error(f"You can set up {per_day} interviews in 24 hours.", wait)
        wait = await self._wait(per_day * ATTEMPTS_PER_INTERVIEW, *own)
        if wait:
            return _error("Too many attempts today.", wait)
        wait = await self._wait(settings.AI_JOBS_PER_DAY, AIUsage.job == job.value)
        if wait:
            return _error("Everyone's interviews for today are used up.", wait)
        return None

    def _own(self, job: AIJob) -> tuple[ColumnElement[bool], ColumnElement[bool]]:
        return AIUsage.user_id == self.user_id, AIUsage.job == job.value

    async def _count(self, *conditions: ColumnElement[bool]) -> int:
        query = select(func.count()).select_from(AIUsage)
        recent = AIUsage.created_at > datetime.now(UTC) - WINDOW
        return await self.session.scalar(query.where(recent, *conditions)) or 0

    async def _wait(self, limit: int, *conditions: ColumnElement[bool]) -> timedelta | None:
        """How long until there is room under the limit, or None if there is room now."""
        now = datetime.now(UTC)
        if limit <= 0:
            return WINDOW
        # With the limit reached, a place opens when the limit-th newest job turns a day old
        blocking = await self.session.scalar(
            select(AIUsage.created_at)
            .where(AIUsage.created_at > now - WINDOW, *conditions)
            .order_by(AIUsage.created_at.desc())
            .offset(limit - 1)
            .limit(1)
        )
        return blocking + WINDOW - now if blocking else None


def _error(reason: str, wait: timedelta) -> RateLimitError:
    seconds = max(1, math.ceil(wait.total_seconds()))
    hours = math.ceil(seconds / 3600)
    when = "within the hour" if hours == 1 else f"in about {hours} hours"
    return RateLimitError(seconds, f"{reason} You can try again {when}.")
