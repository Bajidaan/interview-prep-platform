# Setup Guide: Running Migrations and Tests

This guide will help you set up the development environment and run the database migrations and tests.

## Prerequisites

- Python 3.11+ installed
- PostgreSQL database (for production) or SQLite (for testing)

## Installation Options

### Option 1: Using pip (Recommended for now)

```bash
# Install all dependencies
pip install -r requirements.txt

# Or install user-local (if you don't have admin rights)
pip install --user -r requirements.txt
```

### Option 2: Using Poetry (Recommended for production)

```bash
# Install Poetry first
pip install poetry

# Install dependencies
poetry install

# Activate virtual environment
poetry shell
```

## Environment Setup

1. **Create `.env` file** in the `backend/` directory:

```bash
# Copy example
cp .env.example .env

# Edit .env with your database credentials
# For development, you can use SQLite:
DATABASE_URL=sqlite+aiosqlite:///./dev.db

# For production with PostgreSQL:
# DATABASE_URL=postgresql+asyncpg://user:password@localhost:5432/interview_prep
```

2. **Set Python Scripts Path** (Windows):

The installation warnings indicate that Python scripts are installed in:
`C:\Users\DELL\AppData\Roaming\Python\Python314\Scripts`

Add this to your PATH:
- Open System Properties → Environment Variables
- Edit PATH variable
- Add: `C:\Users\DELL\AppData\Roaming\Python\Python314\Scripts`
- Restart your terminal

## Running Migrations

### Using Alembic directly

```bash
# Upgrade to latest migration
alembic upgrade head

# Check current version
alembic current

# View migration history
alembic history --verbose

# Downgrade one version
alembic downgrade -1

# Downgrade all
alembic downgrade base
```

### Using Python module (if alembic command not found)

```bash
# Upgrade to latest
python -m alembic upgrade head

# Check current version
python -m alembic current
```

## Running Tests

### All Tests

```bash
# Run all tests
pytest

# Run with verbose output
pytest -v

# Run with coverage
pytest --cov=app/models --cov-report=html
```

### Model Tests Only

```bash
# Unit tests for models
pytest tests/unit/test_models.py -v

# Specific test class
pytest tests/unit/test_models.py::TestUserModel -v

# Specific test
pytest tests/unit/test_models.py::TestUserModel::test_create_user -v
```

### Migration Tests Only

```bash
# Integration tests for migrations
pytest tests/integration/test_migrations.py -v

# Specific test
pytest tests/integration/test_migrations.py::TestMigrations::test_migration_up_down -v
```

### Using Python module (if pytest command not found)

```bash
# Run tests
python -m pytest tests/unit/test_models.py -v

# Run with coverage
python -m pytest --cov=app/models --cov-report=html
```

## Troubleshooting

### Issue: "alembic: command not found"

**Solution 1**: Use Python module
```bash
python -m alembic upgrade head
```

**Solution 2**: Add Scripts directory to PATH (see Environment Setup above)

**Solution 3**: Use full path
```bash
C:\Users\DELL\AppData\Roaming\Python\Python314\Scripts\alembic.exe upgrade head
```

### Issue: "pytest: command not found"

**Solution 1**: Use Python module
```bash
python -m pytest tests/unit/test_models.py -v
```

**Solution 2**: Add Scripts directory to PATH (see Environment Setup above)

### Issue: "No module named 'app'"

**Solution**: Make sure you're in the backend directory
```bash
cd backend
python -m pytest tests/unit/test_models.py -v
```

### Issue: Database connection errors

**For Development/Testing**: Use SQLite (no setup required)
```bash
# In .env file:
DATABASE_URL=sqlite+aiosqlite:///./dev.db
```

**For Production**: Ensure PostgreSQL is running
```bash
# Check PostgreSQL status
# Windows: Check Services
# Linux: sudo systemctl status postgresql

# Create database
psql -U postgres
CREATE DATABASE interview_prep;
\q
```

## Quick Start Commands

After installation is complete, run these commands:

```bash
# 1. Navigate to backend directory
cd backend

# 2. Run migrations (create database tables)
python -m alembic upgrade head

# 3. Run tests to verify everything works
python -m pytest tests/unit/test_models.py -v
python -m pytest tests/integration/test_migrations.py -v

# 4. View test coverage
python -m pytest --cov=app/models --cov-report=html
# Open htmlcov/index.html in browser
```

## Verification Checklist

After setup, verify:

- [ ] Dependencies installed successfully
- [ ] `.env` file created with DATABASE_URL
- [ ] Migrations run successfully (`alembic upgrade head`)
- [ ] All model tests pass
- [ ] All migration tests pass
- [ ] Database tables created correctly

## Next Steps

Once setup is complete:

1. **Create seed data** for development
2. **Implement API endpoints** using the models
3. **Set up authentication** with User model
4. **Implement business logic** in services layer
5. **Add more tests** as you build features

## Getting Help

If you encounter issues:

1. Check the error message carefully
2. Verify you're in the correct directory (`backend/`)
3. Ensure all dependencies are installed
4. Check `.env` file configuration
5. Review the documentation in `docs/DATABASE.md`

## Common Commands Reference

```bash
# Migrations
python -m alembic upgrade head          # Apply all migrations
python -m alembic current               # Show current version
python -m alembic history               # Show migration history
python -m alembic downgrade -1          # Rollback one migration

# Testing
python -m pytest -v                     # All tests, verbose
python -m pytest tests/unit/ -v        # Unit tests only
python -m pytest tests/integration/ -v  # Integration tests only
python -m pytest --cov=app/models       # With coverage

# Code Quality
python -m black app/                    # Format code
python -m ruff check app/               # Lint code
python -m mypy app/                     # Type checking
```
