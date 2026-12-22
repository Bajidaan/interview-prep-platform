# Architecture Overview

## System Architecture

The MVP is a React app, one FastAPI service and PostgreSQL. Redis, Celery, S3,
WebSockets, OAuth and payments were removed until a feature needs them.

## Universal AI Interface Pattern

The platform uses a **Universal AI Interface Pattern** for LLM abstraction, providing:

- **Provider Agnosticism**: Switch between OpenAI, Anthropic, or other LLMs without code changes
- **Unified API**: Consistent interface for chat, streaming, and embeddings
- **Cost/Performance Optimization**: Route tasks to appropriate models

### Key Components

```
backend/app/services/
├── interview_service.py      # Create, answer, score: statuses and database work
└── ai/
    ├── interviewer.py        # Prompts, output schemas, checks and one retry
    ├── base.py               # The interface: generate(system, user, schema)
    ├── factory.py            # Picks the provider from DEFAULT_LLM_PROVIDER
    ├── anthropic_provider.py
    ├── openai_provider.py
    └── fake_provider.py      # Sample text, for tests and work without an API key
```

Every AI answer is checked against a Pydantic schema before it is used. The overall score is
calculated in code: 50% content, 25% communication, 25% structure. Skipped questions count as 0.

### Interview statuses

`scheduled` → `in_progress` (first answer) → `evaluating` (being scored) → `completed`

If scoring fails, the interview returns to `in_progress` and can be scored again. If the server
stops during scoring, it can be scored again after 10 minutes.

### Usage limits

`services/usage_limits.py` adds a row to `ai_usage` before each AI job and counts the rows of the
last 24 hours, per user and for everyone. The rows stay when interviews or users are deleted.
`core/rate_limit.py` slows down logins and sign-ups per IP address.

## Technology Stack

### Backend
- FastAPI (Python 3.11+)
- SQLAlchemy 2.0 (async)
- PostgreSQL

### Frontend
- React 18 + TypeScript
- Vite
- Tailwind CSS
- Zustand + TanStack Query
