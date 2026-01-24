# Database Models & Migrations

This document describes the database schema, models, and migration system for the AI Interview Prep Platform.

## Overview

The database uses **PostgreSQL** with **SQLAlchemy 2.0** (async) ORM and **Alembic** for migrations.

## Models

### User Model (`app/models/user.py`)

Represents user accounts in the system.

**Fields:**
- `id` (UUID): Primary key
- `email` (String): Unique email address (indexed)
- `hashed_password` (String): Bcrypt hashed password
- `full_name` (String): User's full name
- `is_active` (Boolean): Account active status
- `is_superuser` (Boolean): Admin privileges flag
- `avatar_url` (String, optional): Profile picture URL
- `created_at`, `updated_at` (DateTime): Timestamps

**Relationships:**
- `interviews`: One-to-many with Interview (cascade delete)
- `subscription`: One-to-one with Subscription
- `analytics_events`: One-to-many with AnalyticsEvent (cascade delete)

**Constraints:**
- Unique email constraint
- Email index for fast lookups

---

### Interview Model (`app/models/interview.py`)

Represents interview sessions.

**Fields:**
- `id` (UUID): Primary key
- `user_id` (UUID): Foreign key to User (cascade delete)
- `title` (String): Interview title
- `interview_type` (String): Type (behavioral, technical, system_design, mixed)
- `status` (String): Status (scheduled, in_progress, completed, cancelled)
- `target_role` (String, optional): Target job role
- `target_company` (String, optional): Target company
- `difficulty_level` (Integer): Difficulty 1-10
- `total_duration_seconds` (Integer): Total duration
- `overall_score` (Integer, optional): Score 0-100
- `notes` (Text, optional): User notes
- `started_at`, `completed_at` (DateTime, optional): Session timestamps
- `created_at`, `updated_at` (DateTime): Timestamps

**Relationships:**
- `user`: Many-to-one with User
- `responses`: One-to-many with Response (cascade delete)

**Constraints:**
- `difficulty_level` must be between 1 and 10
- `overall_score` must be between 0 and 100 (if not null)
- `total_duration_seconds` must be >= 0

**Indexes:**
- `user_id` (single)
- `(user_id, status)` (composite)
- `(user_id, created_at)` (composite)

---

### Question Model (`app/models/question.py`)

Question bank for interviews.

**Fields:**
- `id` (UUID): Primary key
- `text` (Text): Question text
- `category` (String): Category (behavioral, technical, system_design, coding, situational)
- `difficulty` (String): Difficulty (easy, medium, hard)
- `expected_duration_seconds` (Integer): Expected answer duration
- `tags` (Array[String], optional): Tags for categorization
- `ideal_answer_points` (Text, optional): Key points for ideal answer
- `follow_up_questions` (Text, optional): Follow-up questions
- `is_active` (Boolean): Whether question is active
- `times_asked` (Integer): Usage counter
- `average_score` (Integer, optional): Average score 0-100
- `created_at`, `updated_at` (DateTime): Timestamps

**Constraints:**
- `expected_duration_seconds` must be > 0
- `times_asked` must be >= 0
- `average_score` must be between 0 and 100 (if not null)

**Indexes:**
- `category` (single)
- `difficulty` (single)
- `(category, difficulty)` (composite)
- `(is_active, category)` (composite)

---

### Response Model (`app/models/response.py`)

User responses to interview questions.

**Fields:**
- `id` (UUID): Primary key
- `interview_id` (UUID): Foreign key to Interview (cascade delete)
- `question_id` (UUID): Foreign key to Question
- `transcript` (Text, optional): Transcribed answer
- `audio_url` (String, optional): Audio recording URL
- `video_url` (String, optional): Video recording URL
- `duration_seconds` (Integer): Response duration
- `order_index` (Integer): Order in interview
- `created_at`, `updated_at` (DateTime): Timestamps

**Relationships:**
- `interview`: Many-to-one with Interview
- `question`: Many-to-one with Question
- `feedback`: One-to-one with Feedback (cascade delete)

**Constraints:**
- `duration_seconds` must be >= 0

**Indexes:**
- `interview_id` (single)
- `(interview_id, order_index)` (composite)

---

### Feedback Model (`app/models/feedback.py`)

AI-generated feedback for responses.

**Fields:**
- `id` (UUID): Primary key
- `response_id` (UUID): Foreign key to Response (cascade delete, unique)
- `overall_score` (Integer): Overall score 0-100
- `content_score` (Integer): Content quality score 0-100
- `communication_score` (Integer): Communication score 0-100
- `structure_score` (Integer): Structure score 0-100
- `summary` (Text): Feedback summary
- `strengths` (JSONB): Strengths breakdown
- `improvements` (JSONB): Areas for improvement
- `detailed_feedback` (Text, optional): Detailed feedback
- `ideal_answer_comparison` (Text, optional): Comparison with ideal answer
- `llm_provider` (Text, optional): LLM provider used
- `created_at`, `updated_at` (DateTime): Timestamps

**Relationships:**
- `response`: One-to-one with Response

**Constraints:**
- All score fields must be between 0 and 100
- `response_id` is unique (one feedback per response)

---

### AnalyticsEvent Model (`app/models/analytics.py`)

Event tracking for analytics.

**Fields:**
- `id` (UUID): Primary key
- `user_id` (UUID): Foreign key to User (cascade delete)
- `event_type` (String): Event type/name
- `event_data` (JSONB): Event metadata
- `created_at`, `updated_at` (DateTime): Timestamps

**Relationships:**
- `user`: Many-to-one with User

**Indexes:**
- `user_id` (single)
- `event_type` (single)
- `(user_id, created_at)` (composite)
- `(event_type, created_at)` (composite)

---

### Subscription Model (`app/models/subscription.py`)

User subscription/payment information.

**Fields:**
- `id` (UUID): Primary key
- `user_id` (UUID): Foreign key to User (cascade delete, unique)
- `plan` (String): Plan type (free, basic, pro, enterprise)
- `status` (String): Status (active, cancelled, expired, past_due)
- `stripe_customer_id` (String, optional): Stripe customer ID
- `stripe_subscription_id` (String, optional): Stripe subscription ID
- `current_period_start` (DateTime, optional): Billing period start
- `current_period_end` (DateTime, optional): Billing period end
- `created_at`, `updated_at` (DateTime): Timestamps

**Relationships:**
- `user`: One-to-one with User

**Constraints:**
- `user_id` is unique (one subscription per user)

---

## Migrations

### Migration System

We use **Alembic** for database migrations with the following configuration:

- **Location**: `alembic/versions/`
- **Environment**: `alembic/env.py`
- **Config**: `alembic/alembic.ini`

### Initial Migration

**File**: `alembic/versions/2026_01_24_1530-001_initial_schema.py`

Creates all tables with:
- Proper column types and constraints
- Foreign key relationships with cascade deletes
- Check constraints for data validation
- Indexes for query optimization
- Unique constraints

### Running Migrations

```bash
# Upgrade to latest
alembic upgrade head

# Downgrade one version
alembic downgrade -1

# Downgrade to base (remove all)
alembic downgrade base

# Create new migration
alembic revision --autogenerate -m "description"

# View current version
alembic current

# View migration history
alembic history
```

### Migration Best Practices

1. **Always review autogenerated migrations** before applying
2. **Test migrations** on a development database first
3. **Include both upgrade and downgrade** functions
4. **Use transactions** for data migrations
5. **Document complex migrations** with comments

---

## Database Constraints Summary

### Check Constraints

- **Interview**: `difficulty_level` (1-10), `overall_score` (0-100), `total_duration_seconds` (>= 0)
- **Question**: `expected_duration_seconds` (> 0), `times_asked` (>= 0), `average_score` (0-100)
- **Response**: `duration_seconds` (>= 0)
- **Feedback**: All score fields (0-100)

### Foreign Key Constraints

All foreign keys use **CASCADE DELETE** to maintain referential integrity:
- User deletion → cascades to Interviews, Subscriptions, AnalyticsEvents
- Interview deletion → cascades to Responses
- Response deletion → cascades to Feedback

### Unique Constraints

- `users.email`: Unique email addresses
- `subscriptions.user_id`: One subscription per user
- `feedback.response_id`: One feedback per response

### Indexes

**Single Column Indexes:**
- `users.email`
- `interviews.user_id`
- `questions.category`, `questions.difficulty`
- `responses.interview_id`
- `analytics_events.user_id`, `analytics_events.event_type`

**Composite Indexes:**
- `interviews(user_id, status)` - Filter user's interviews by status
- `interviews(user_id, created_at)` - User's recent interviews
- `questions(category, difficulty)` - Filter questions
- `questions(is_active, category)` - Active questions by category
- `responses(interview_id, order_index)` - Ordered responses
- `analytics_events(user_id, created_at)` - User activity timeline
- `analytics_events(event_type, created_at)` - Event type timeline

---

## Testing

### Unit Tests (`tests/unit/test_models.py`)

Tests for each model:
- Model instantiation
- Field validation
- Constraint enforcement
- Relationship loading
- Cascade deletes

### Integration Tests (`tests/integration/test_migrations.py`)

Tests for migrations:
- Migration up/down
- Foreign key constraints
- Index creation
- Check constraint enforcement
- Cascade delete behavior
- Unique constraint enforcement

### Running Tests

```bash
# Run all tests
pytest

# Run only model tests
pytest tests/unit/test_models.py

# Run only migration tests
pytest tests/integration/test_migrations.py

# Run with coverage
pytest --cov=app/models --cov-report=html
```

---

## Schema Diagram

```
┌─────────────┐
│    User     │
└──────┬──────┘
       │
       ├─────────────────┐
       │                 │
       ▼                 ▼
┌─────────────┐   ┌──────────────┐
│ Subscription│   │ Analytics    │
│             │   │   Event      │
└─────────────┘   └──────────────┘
       │
       ▼
┌─────────────┐
│  Interview  │
└──────┬──────┘
       │
       ▼
┌─────────────┐      ┌──────────────┐
│  Response   │◄─────│   Question   │
└──────┬──────┘      └──────────────┘
       │
       ▼
┌─────────────┐
│  Feedback   │
└─────────────┘
```

---

## Success Criteria ✓

- [x] **Proper types**: All fields use appropriate SQLAlchemy types (UUID, String, Integer, Text, JSONB, etc.)
- [x] **Relationships**: Bidirectional relationships with proper back_populates
- [x] **Constraints**: Check constraints for score ranges, durations, and other validations
- [x] **Foreign Keys**: All FKs with CASCADE DELETE where appropriate
- [x] **Indexes**: Single and composite indexes for query optimization
- [x] **Migrations**: Initial migration created with upgrade/downgrade
- [x] **Tests**: Comprehensive unit and integration tests
- [x] **Schema Match**: Matches architecture specification

---

## Next Steps

After completing this task, you can:

1. **Apply migrations** to your database
2. **Run tests** to verify everything works
3. **Create seed data** for development
4. **Implement repositories** for data access
5. **Build API endpoints** using these models
