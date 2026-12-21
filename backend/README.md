# Interview Prep Platform - Backend

FastAPI backend for the AI Interview Prep Platform.

## Setup

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # Linux/Mac
.\venv\Scripts\activate   # Windows

# Install dependencies
pip install -r requirements-dev.txt

# Create the database tables
alembic upgrade head

# Run development server
uvicorn app.main:app --reload
```

## AI provider

Set these in `.env`:

- `DEFAULT_LLM_PROVIDER=anthropic` with `ANTHROPIC_API_KEY`, or
- `DEFAULT_LLM_PROVIDER=openai` with `OPENAI_API_KEY`, or
- `DEFAULT_LLM_PROVIDER=fake` for sample text without a key (refused in production).

The model must support structured outputs and reasoning effort; see `.env.example`.

## Database Migrations

```bash
# Create a new migration
alembic revision --autogenerate -m "description"

# Apply migrations
alembic upgrade head

# Rollback one migration
alembic downgrade -1
```

## Running Tests

The tests need PostgreSQL and **erase the database they use**, so its name must end in
`_test`. The default is `interview_prep_test` on localhost; set `TEST_DATABASE_URL` to change it.
Run only one test session at a time against the same database.

```bash
pytest
pytest --cov=app tests/
```

## API Documentation

- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc
