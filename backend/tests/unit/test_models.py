"""Unit tests for database models."""

import uuid
from datetime import datetime

import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.analytics import AnalyticsEvent
from app.models.feedback import Feedback
from app.models.interview import Interview, InterviewStatus, InterviewType
from app.models.question import Question, QuestionCategory, QuestionDifficulty
from app.models.response import Response
from app.models.subscription import Subscription, SubscriptionPlan, SubscriptionStatus
from app.models.user import User


class TestUserModel:
    """Test User model."""

    @pytest.mark.asyncio
    async def test_create_user(self, db_session: AsyncSession):
        """Test creating a user."""
        user = User(
            email="test@example.com",
            hashed_password="hashed_password",
            full_name="Test User",
            is_active=True,
            is_superuser=False,
        )
        db_session.add(user)
        await db_session.commit()
        await db_session.refresh(user)

        assert user.id is not None
        assert user.email == "test@example.com"
        assert user.full_name == "Test User"
        assert user.is_active is True
        assert user.created_at is not None
        assert user.updated_at is not None

    @pytest.mark.asyncio
    async def test_user_email_unique_constraint(self, db_session: AsyncSession):
        """Test that email must be unique."""
        user1 = User(
            email="duplicate@example.com",
            hashed_password="password1",
            full_name="User One",
        )
        db_session.add(user1)
        await db_session.commit()

        user2 = User(
            email="duplicate@example.com",
            hashed_password="password2",
            full_name="User Two",
        )
        db_session.add(user2)

        with pytest.raises(IntegrityError):
            await db_session.commit()

    @pytest.mark.asyncio
    async def test_user_relationships(self, db_session: AsyncSession):
        """Test user relationships with interviews and subscription."""
        user = User(
            email="relationships@example.com",
            hashed_password="password",
            full_name="Relationship Test",
        )
        db_session.add(user)
        await db_session.flush()

        # Add interview
        interview = Interview(
            user_id=user.id,
            title="Test Interview",
            interview_type=InterviewType.TECHNICAL.value,
            status=InterviewStatus.SCHEDULED.value,
        )
        db_session.add(interview)

        # Add subscription
        subscription = Subscription(
            user_id=user.id,
            plan=SubscriptionPlan.FREE.value,
            status=SubscriptionStatus.ACTIVE.value,
        )
        db_session.add(subscription)

        await db_session.commit()
        await db_session.refresh(user, ["interviews", "subscription"])

        assert len(user.interviews) == 1
        assert user.subscription is not None
        assert user.subscription.plan == SubscriptionPlan.FREE.value


class TestInterviewModel:
    """Test Interview model."""

    @pytest.mark.asyncio
    async def test_create_interview(self, db_session: AsyncSession):
        """Test creating an interview."""
        user = User(
            email="interview@example.com",
            hashed_password="password",
            full_name="Interview User",
        )
        db_session.add(user)
        await db_session.flush()

        interview = Interview(
            user_id=user.id,
            title="Technical Interview",
            interview_type=InterviewType.TECHNICAL.value,
            status=InterviewStatus.SCHEDULED.value,
            difficulty_level=7,
        )
        db_session.add(interview)
        await db_session.commit()
        await db_session.refresh(interview)

        assert interview.id is not None
        assert interview.title == "Technical Interview"
        assert interview.difficulty_level == 7
        assert interview.total_duration_seconds == 0

    @pytest.mark.asyncio
    async def test_interview_difficulty_constraint(self, db_session: AsyncSession):
        """Test difficulty level constraint (1-10)."""
        user = User(
            email="constraint@example.com",
            hashed_password="password",
            full_name="Constraint User",
        )
        db_session.add(user)
        await db_session.flush()

        # Test invalid difficulty (too high)
        interview = Interview(
            user_id=user.id,
            title="Invalid Interview",
            difficulty_level=15,  # Invalid
        )
        db_session.add(interview)

        with pytest.raises(IntegrityError):
            await db_session.commit()

    @pytest.mark.asyncio
    async def test_interview_score_constraint(self, db_session: AsyncSession):
        """Test overall score constraint (0-100)."""
        user = User(
            email="score@example.com",
            hashed_password="password",
            full_name="Score User",
        )
        db_session.add(user)
        await db_session.flush()

        interview = Interview(
            user_id=user.id,
            title="Score Test",
            overall_score=150,  # Invalid
        )
        db_session.add(interview)

        with pytest.raises(IntegrityError):
            await db_session.commit()

    @pytest.mark.asyncio
    async def test_interview_cascade_delete(self, db_session: AsyncSession):
        """Test cascade delete when user is deleted."""
        user = User(
            email="cascade@example.com",
            hashed_password="password",
            full_name="Cascade User",
        )
        db_session.add(user)
        await db_session.flush()

        interview = Interview(
            user_id=user.id,
            title="Cascade Test",
        )
        db_session.add(interview)
        await db_session.commit()

        # Delete user
        await db_session.delete(user)
        await db_session.commit()

        # Interview should be deleted
        result = await db_session.execute(
            select(Interview).where(Interview.id == interview.id)
        )
        assert result.scalar_one_or_none() is None


class TestQuestionModel:
    """Test Question model."""

    @pytest.mark.asyncio
    async def test_create_question(self, db_session: AsyncSession):
        """Test creating a question."""
        question = Question(
            text="What is polymorphism?",
            category=QuestionCategory.TECHNICAL.value,
            difficulty=QuestionDifficulty.MEDIUM.value,
            expected_duration_seconds=300,
            tags=["OOP", "Python"],
        )
        db_session.add(question)
        await db_session.commit()
        await db_session.refresh(question)

        assert question.id is not None
        assert question.text == "What is polymorphism?"
        assert question.category == QuestionCategory.TECHNICAL.value
        assert question.tags == ["OOP", "Python"]
        assert question.times_asked == 0

    @pytest.mark.asyncio
    async def test_question_duration_constraint(self, db_session: AsyncSession):
        """Test expected duration must be positive."""
        question = Question(
            text="Invalid question",
            category=QuestionCategory.TECHNICAL.value,
            difficulty=QuestionDifficulty.EASY.value,
            expected_duration_seconds=0,  # Invalid
        )
        db_session.add(question)

        with pytest.raises(IntegrityError):
            await db_session.commit()

    @pytest.mark.asyncio
    async def test_question_score_constraint(self, db_session: AsyncSession):
        """Test average score constraint (0-100)."""
        question = Question(
            text="Score test",
            category=QuestionCategory.TECHNICAL.value,
            difficulty=QuestionDifficulty.EASY.value,
            average_score=150,  # Invalid
        )
        db_session.add(question)

        with pytest.raises(IntegrityError):
            await db_session.commit()


class TestResponseModel:
    """Test Response model."""

    @pytest.mark.asyncio
    async def test_create_response(self, db_session: AsyncSession):
        """Test creating a response."""
        # Create dependencies
        user = User(
            email="response@example.com",
            hashed_password="password",
            full_name="Response User",
        )
        db_session.add(user)
        await db_session.flush()

        interview = Interview(
            user_id=user.id,
            title="Response Test Interview",
        )
        db_session.add(interview)
        await db_session.flush()

        question = Question(
            text="Test question",
            category=QuestionCategory.TECHNICAL.value,
            difficulty=QuestionDifficulty.EASY.value,
        )
        db_session.add(question)
        await db_session.flush()

        response = Response(
            interview_id=interview.id,
            question_id=question.id,
            transcript="This is my answer",
            duration_seconds=120,
            order_index=1,
        )
        db_session.add(response)
        await db_session.commit()
        await db_session.refresh(response)

        assert response.id is not None
        assert response.transcript == "This is my answer"
        assert response.duration_seconds == 120

    @pytest.mark.asyncio
    async def test_response_duration_constraint(self, db_session: AsyncSession):
        """Test duration must be non-negative."""
        user = User(
            email="duration@example.com",
            hashed_password="password",
            full_name="Duration User",
        )
        db_session.add(user)
        await db_session.flush()

        interview = Interview(user_id=user.id, title="Test")
        db_session.add(interview)
        await db_session.flush()

        question = Question(
            text="Test",
            category=QuestionCategory.TECHNICAL.value,
            difficulty=QuestionDifficulty.EASY.value,
        )
        db_session.add(question)
        await db_session.flush()

        response = Response(
            interview_id=interview.id,
            question_id=question.id,
            duration_seconds=-10,  # Invalid
        )
        db_session.add(response)

        with pytest.raises(IntegrityError):
            await db_session.commit()


class TestFeedbackModel:
    """Test Feedback model."""

    @pytest.mark.asyncio
    async def test_create_feedback(self, db_session: AsyncSession):
        """Test creating feedback."""
        # Create dependencies
        user = User(
            email="feedback@example.com",
            hashed_password="password",
            full_name="Feedback User",
        )
        db_session.add(user)
        await db_session.flush()

        interview = Interview(user_id=user.id, title="Feedback Test")
        db_session.add(interview)
        await db_session.flush()

        question = Question(
            text="Test",
            category=QuestionCategory.TECHNICAL.value,
            difficulty=QuestionDifficulty.EASY.value,
        )
        db_session.add(question)
        await db_session.flush()

        response = Response(
            interview_id=interview.id,
            question_id=question.id,
        )
        db_session.add(response)
        await db_session.flush()

        feedback = Feedback(
            response_id=response.id,
            overall_score=85,
            content_score=80,
            communication_score=90,
            structure_score=85,
            summary="Good answer overall",
            strengths={"clarity": "Very clear explanation"},
            improvements={"depth": "Could provide more examples"},
        )
        db_session.add(feedback)
        await db_session.commit()
        await db_session.refresh(feedback)

        assert feedback.id is not None
        assert feedback.overall_score == 85
        assert feedback.summary == "Good answer overall"

    @pytest.mark.asyncio
    async def test_feedback_score_constraints(self, db_session: AsyncSession):
        """Test score constraints (0-100)."""
        user = User(
            email="score_constraint@example.com",
            hashed_password="password",
            full_name="Score User",
        )
        db_session.add(user)
        await db_session.flush()

        interview = Interview(user_id=user.id, title="Test")
        db_session.add(interview)
        await db_session.flush()

        question = Question(
            text="Test",
            category=QuestionCategory.TECHNICAL.value,
            difficulty=QuestionDifficulty.EASY.value,
        )
        db_session.add(question)
        await db_session.flush()

        response = Response(
            interview_id=interview.id,
            question_id=question.id,
        )
        db_session.add(response)
        await db_session.flush()

        feedback = Feedback(
            response_id=response.id,
            overall_score=150,  # Invalid
            content_score=80,
            communication_score=90,
            structure_score=85,
            summary="Test",
        )
        db_session.add(feedback)

        with pytest.raises(IntegrityError):
            await db_session.commit()


class TestAnalyticsEventModel:
    """Test AnalyticsEvent model."""

    @pytest.mark.asyncio
    async def test_create_analytics_event(self, db_session: AsyncSession):
        """Test creating an analytics event."""
        user = User(
            email="analytics@example.com",
            hashed_password="password",
            full_name="Analytics User",
        )
        db_session.add(user)
        await db_session.flush()

        event = AnalyticsEvent(
            user_id=user.id,
            event_type="interview_started",
            event_data={"interview_id": str(uuid.uuid4()), "timestamp": datetime.utcnow().isoformat()},
        )
        db_session.add(event)
        await db_session.commit()
        await db_session.refresh(event)

        assert event.id is not None
        assert event.event_type == "interview_started"
        assert "interview_id" in event.event_data


class TestSubscriptionModel:
    """Test Subscription model."""

    @pytest.mark.asyncio
    async def test_create_subscription(self, db_session: AsyncSession):
        """Test creating a subscription."""
        user = User(
            email="subscription@example.com",
            hashed_password="password",
            full_name="Subscription User",
        )
        db_session.add(user)
        await db_session.flush()

        subscription = Subscription(
            user_id=user.id,
            plan=SubscriptionPlan.PRO.value,
            status=SubscriptionStatus.ACTIVE.value,
            stripe_customer_id="cus_123",
        )
        db_session.add(subscription)
        await db_session.commit()
        await db_session.refresh(subscription)

        assert subscription.id is not None
        assert subscription.plan == SubscriptionPlan.PRO.value
        assert subscription.stripe_customer_id == "cus_123"

    @pytest.mark.asyncio
    async def test_subscription_unique_per_user(self, db_session: AsyncSession):
        """Test that a user can only have one subscription."""
        user = User(
            email="unique_sub@example.com",
            hashed_password="password",
            full_name="Unique Sub User",
        )
        db_session.add(user)
        await db_session.flush()

        sub1 = Subscription(
            user_id=user.id,
            plan=SubscriptionPlan.FREE.value,
        )
        db_session.add(sub1)
        await db_session.commit()

        sub2 = Subscription(
            user_id=user.id,
            plan=SubscriptionPlan.PRO.value,
        )
        db_session.add(sub2)

        with pytest.raises(IntegrityError):
            await db_session.commit()
