# Architecture Overview

## System Architecture

See [architecture.md](../architecture.md) for the complete system architecture diagram.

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
- Celery + Redis
- PostgreSQL

### Frontend
- React 18 + TypeScript
- Vite
- Tailwind CSS
- Zustand + TanStack Query
