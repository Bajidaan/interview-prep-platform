# Quick Reference: Database Models

## Model Summary

| Model | Table Name | Primary Use | Key Relationships |
|-------|------------|-------------|-------------------|
| **User** | `users` | User accounts | → interviews, subscription, analytics_events |
| **Interview** | `interviews` | Interview sessions | ← user, → responses |
| **Question** | `questions` | Question bank | ← responses |
| **Response** | `responses` | User answers | ← interview, ← question, → feedback |
| **Feedback** | `feedback` | AI feedback | ← response |
| **AnalyticsEvent** | `analytics_events` | Event tracking | ← user |
| **Subscription** | `subscriptions` | Payment/plans | ← user |

## Quick Import

```python
from app.models import (
    User,
    Interview,
    Question,
    Response,
    Feedback,
    AnalyticsEvent,
    Subscription,
)
```

## Common Queries

### Create User with Subscription
```python
user = User(
    email="user@example.com",
    hashed_password="...",
    full_name="John Doe",
)
subscription = Subscription(
    user_id=user.id,
    plan=SubscriptionPlan.FREE.value,
    status=SubscriptionStatus.ACTIVE.value,
)
db.add_all([user, subscription])
await db.commit()
```

### Create Interview with Responses
```python
interview = Interview(
    user_id=user.id,
    title="Software Engineer Interview",
    interview_type=InterviewType.TECHNICAL.value,
    status=InterviewStatus.IN_PROGRESS.value,
    difficulty_level=7,
)
db.add(interview)
await db.flush()

response = Response(
    interview_id=interview.id,
    question_id=question.id,
    transcript="My answer...",
    duration_seconds=180,
    order_index=1,
)
db.add(response)
await db.commit()
```

### Add Feedback to Response
```python
feedback = Feedback(
    response_id=response.id,
    overall_score=85,
    content_score=80,
    communication_score=90,
    structure_score=85,
    summary="Great answer with good structure",
    strengths={"clarity": "Very clear explanation"},
    improvements={"depth": "Could add more examples"},
)
db.add(feedback)
await db.commit()
```

### Track Analytics Event
```python
event = AnalyticsEvent(
    user_id=user.id,
    event_type="interview_completed",
    event_data={
        "interview_id": str(interview.id),
        "score": 85,
        "duration": 1800,
    },
)
db.add(event)
await db.commit()
```

### Query with Relationships
```python
# Get user with all interviews
result = await db.execute(
    select(User)
    .options(selectinload(User.interviews))
    .where(User.email == "user@example.com")
)
user = result.scalar_one()

# Get interview with responses and feedback
result = await db.execute(
    select(Interview)
    .options(
        selectinload(Interview.responses)
        .selectinload(Response.feedback)
    )
    .where(Interview.id == interview_id)
)
interview = result.scalar_one()

# Get user's recent analytics events
result = await db.execute(
    select(AnalyticsEvent)
    .where(AnalyticsEvent.user_id == user.id)
    .order_by(AnalyticsEvent.created_at.desc())
    .limit(10)
)
events = result.scalars().all()
```

## Enums

### InterviewStatus
- `SCHEDULED`
- `IN_PROGRESS`
- `COMPLETED`
- `CANCELLED`

### InterviewType
- `BEHAVIORAL`
- `TECHNICAL`
- `SYSTEM_DESIGN`
- `MIXED`

### QuestionCategory
- `BEHAVIORAL`
- `TECHNICAL`
- `SYSTEM_DESIGN`
- `CODING`
- `SITUATIONAL`

### QuestionDifficulty
- `EASY`
- `MEDIUM`
- `HARD`

### SubscriptionPlan
- `FREE`
- `BASIC`
- `PRO`
- `ENTERPRISE`

### SubscriptionStatus
- `ACTIVE`
- `CANCELLED`
- `EXPIRED`
- `PAST_DUE`

## Constraints to Remember

### Score Fields (0-100)
- `Interview.overall_score`
- `Question.average_score`
- `Feedback.overall_score`
- `Feedback.content_score`
- `Feedback.communication_score`
- `Feedback.structure_score`

### Difficulty (1-10)
- `Interview.difficulty_level`

### Positive Durations
- `Interview.total_duration_seconds` (>= 0)
- `Question.expected_duration_seconds` (> 0)
- `Response.duration_seconds` (>= 0)

### Unique Fields
- `User.email`
- `Subscription.user_id` (one per user)
- `Feedback.response_id` (one per response)

## Cascade Deletes

When you delete:
- **User** → Deletes: interviews, subscription, analytics_events
- **Interview** → Deletes: responses
- **Response** → Deletes: feedback

## Indexes for Performance

Use these indexed fields in WHERE clauses:
- `User.email`
- `Interview.user_id`, `Interview.status`
- `Question.category`, `Question.difficulty`, `Question.is_active`
- `Response.interview_id`
- `AnalyticsEvent.user_id`, `AnalyticsEvent.event_type`

Composite indexes optimize:
- `Interview(user_id, status)` - User's interviews by status
- `Interview(user_id, created_at)` - User's recent interviews
- `Question(category, difficulty)` - Filter questions
- `Response(interview_id, order_index)` - Ordered responses
- `AnalyticsEvent(user_id, created_at)` - User activity timeline
