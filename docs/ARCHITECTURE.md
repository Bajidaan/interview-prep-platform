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
backend/app/services/ai/
├── base.py           # Abstract LLM interface
├── factory.py        # Provider factory
├── openai_provider.py    # OpenAI implementation
├── anthropic_provider.py # Anthropic implementation
├── evaluator.py      # Answer evaluation
├── feedback_generator.py # Feedback generation
└── question_generator.py # Dynamic Q generation
```

### Usage Example

```python
from app.services.ai import LLMFactory, Message, MessageRole

# Get default provider (configured in .env)
provider = LLMFactory.create()

# Or specify provider
provider = LLMFactory.create("anthropic")

# Use unified interface
response = await provider.chat_async([
    Message(role=MessageRole.SYSTEM, content="You are a helpful assistant."),
    Message(role=MessageRole.USER, content="Hello!"),
])
```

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
