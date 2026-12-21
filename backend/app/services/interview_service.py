"""Runs an interview: create with questions, save answers, score."""

from datetime import UTC, datetime, timedelta
from uuid import UUID

from sqlalchemy import func, or_, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import (
    ConflictError,
    InterviewAlreadyCompletedError,
    InterviewError,
    InterviewNotFoundError,
    QuestionNotFoundError,
)
from app.models.ai_usage import AIJob
from app.models.feedback import Feedback
from app.models.interview import Interview, InterviewStatus
from app.models.question import Question, QuestionDifficulty
from app.models.response import Response
from app.repositories.interview_repository import InterviewRepository
from app.schemas.interview import AnswerSave, InterviewCreate
from app.services.ai import BaseLLMProvider, interviewer
from app.services.usage_limits import UsageLimits

# If the server stops while scoring, the interview can be scored again after this long.
# It must be longer than the slowest AI request: 2 attempts x 2 tries x 90 seconds.
SCORING_TIMEOUT = timedelta(minutes=10)


class InterviewService:
    """Interview workflow for one user.

    AI requests can take a minute, so each method commits before making one. That returns the
    database connection to the pool instead of holding it while waiting.
    """

    def __init__(self, session: AsyncSession, user_id: UUID):
        self.session = session
        self.user_id = user_id
        self.repo = InterviewRepository(session)
        self.limits = UsageLimits(session, user_id)

    async def get(self, interview_id: UUID) -> Interview:
        """Return an interview with its questions, or 404 if it isn't this user's."""
        interview = await self.repo.get_detail(interview_id, self.user_id)
        if interview is None:
            raise InterviewNotFoundError(interview_id)
        return interview

    async def create(self, data: InterviewCreate, provider: BaseLLMProvider) -> Interview:
        """Write the questions, then save everything together. If the AI fails, nothing is saved."""
        usage_id = await self.limits.reserve(AIJob.QUESTIONS)
        try:
            return await self._write(data, provider)
        except Exception:
            await self.limits.mark_failed(usage_id)
            raise

    async def _write(self, data: InterviewCreate, provider: BaseLLMProvider) -> Interview:
        generated = await interviewer.generate_questions(
            provider,
            role=data.target_role,
            company=data.target_company,
            job_description=data.job_description,
            interview_type=data.interview_type,
            difficulty=data.difficulty_level,
        )

        fields = data.model_dump()
        if fields["title"] is None:
            parts = [data.target_role, data.target_company]
            fields["title"] = " at ".join(p for p in parts if p)[:255]
        interview = Interview(user_id=self.user_id, **fields)
        self.session.add(interview)
        await self.session.flush()

        for number, item in enumerate(generated, start=1):
            question = Question(
                interview_id=interview.id,
                text=item.text,
                category=item.category.value,
                difficulty=_difficulty_name(data.difficulty_level),
                ideal_answer_points="\n".join(" ".join(p.split()) for p in item.key_points),
            )
            self.session.add(
                Response(interview_id=interview.id, question=question, order_index=number)
            )
        await self.session.commit()
        return await self.get(interview.id)

    async def save_answer(
        self, interview_id: UUID, response_id: UUID, data: AnswerSave
    ) -> Interview:
        """Save or replace one answer. Not possible once scoring has begun."""
        interview = await self.repo.lock_for_user(interview_id, self.user_id)
        if interview is None:
            raise InterviewNotFoundError(interview_id)
        self._check_open(interview)
        response = await self.session.get(Response, response_id)
        if response is None or response.interview_id != interview.id:
            raise QuestionNotFoundError(response_id)

        response.transcript = data.answer or None
        response.duration_seconds = data.duration_seconds
        interview.status = InterviewStatus.IN_PROGRESS.value
        interview.started_at = interview.started_at or datetime.now(UTC)
        await self.session.commit()
        return await self.get(interview_id)

    async def complete(self, interview_id: UUID, provider: BaseLLMProvider) -> Interview:
        """Score the interview. Calling this again after it finished returns the same result."""
        interview = await self.get(interview_id)
        if interview.status == InterviewStatus.COMPLETED.value:
            return interview
        if not any(r.transcript for r in interview.responses):
            raise InterviewError("Answer at least one question first")

        await self._claim_for_scoring(interview_id)
        # Read again: an answer may have changed just before the claim
        interview = await self.get(interview_id)
        usage_id = None
        try:
            usage_id = await self.limits.reserve(AIJob.SCORING)
            answered = [r for r in interview.responses if r.transcript]
            evaluations = await interviewer.evaluate_answers(
                provider,
                job={
                    "role": interview.target_role,
                    "company": interview.target_company,
                    "job_description": interview.job_description,
                    "difficulty": interview.difficulty_level,
                },
                answers=[
                    {
                        "question_number": r.order_index,
                        "question": r.question.text,
                        "key_points": (r.question.ideal_answer_points or "").splitlines(),
                        "answer": r.transcript,
                    }
                    for r in answered
                ],
            )
            return await self._save_scores(interview_id, evaluations, provider.label)
        except Exception:
            await self._release(interview_id)
            if usage_id:
                await self.limits.mark_failed(usage_id)
            raise

    async def _claim_for_scoring(self, interview_id: UUID) -> None:
        """Mark the interview as being scored, so a double click can't pay for scoring twice."""
        claimed = await self.session.execute(
            update(Interview)
            .where(
                Interview.id == interview_id,
                or_(
                    Interview.status == InterviewStatus.IN_PROGRESS.value,
                    (Interview.status == InterviewStatus.EVALUATING.value)
                    & (Interview.updated_at < func.now() - SCORING_TIMEOUT),
                ),
            )
            .values(status=InterviewStatus.EVALUATING.value)
            .execution_options(synchronize_session=False)
        )
        await self.session.commit()
        if claimed.rowcount == 0:
            raise ConflictError("This interview is already being scored")

    async def _save_scores(
        self,
        interview_id: UUID,
        evaluations: dict[int, interviewer.AnswerEvaluation],
        provider_label: str,
    ) -> Interview:
        locked = await self.repo.lock_for_user(interview_id, self.user_id)
        if locked is None:
            raise InterviewNotFoundError(interview_id)  # deleted while scoring
        interview = await self.get(interview_id)
        if interview.status == InterviewStatus.COMPLETED.value:
            return interview

        for response in interview.responses:
            evaluation = evaluations.get(response.order_index)
            if evaluation is None:
                continue
            response.feedback = Feedback(
                overall_score=evaluation.overall_score,
                content_score=evaluation.content_score,
                communication_score=evaluation.communication_score,
                structure_score=evaluation.structure_score,
                summary=evaluation.summary,
                strengths=evaluation.strengths,
                improvements=evaluation.improvements,
                ideal_answer_comparison=evaluation.example_answer,
                llm_provider=provider_label,
            )
        # Skipped questions count as 0
        total = sum(e.overall_score for e in evaluations.values())
        interview.overall_score = round(total / len(interview.responses))
        interview.total_duration_seconds = sum(r.duration_seconds for r in interview.responses)
        interview.status = InterviewStatus.COMPLETED.value
        interview.completed_at = datetime.now(UTC)
        await self.session.commit()
        return await self.get(interview_id)

    async def _release(self, interview_id: UUID) -> None:
        """Reopen the interview after failed scoring, so the user can try again."""
        await self.session.rollback()
        await self.session.execute(
            update(Interview)
            .where(
                Interview.id == interview_id,
                Interview.status == InterviewStatus.EVALUATING.value,
            )
            .values(status=InterviewStatus.IN_PROGRESS.value)
            .execution_options(synchronize_session=False)
        )
        await self.session.commit()

    @staticmethod
    def _check_open(interview: Interview) -> None:
        if interview.status == InterviewStatus.COMPLETED.value:
            raise InterviewAlreadyCompletedError()
        if interview.status == InterviewStatus.EVALUATING.value:
            raise ConflictError("This interview is being scored")


def _difficulty_name(level: int) -> str:
    if level <= 3:
        return QuestionDifficulty.EASY.value
    if level <= 7:
        return QuestionDifficulty.MEDIUM.value
    return QuestionDifficulty.HARD.value
