# Database Session Quick Reference

## Quick Import

```python
from app.db import (
    get_db,           # FastAPI dependency
    get_session,      # Context manager
    transaction,      # Transaction context
    check_db_health,  # Health check
    get_pool_status,  # Pool monitoring
)
```

## Common Patterns

### 1. FastAPI Endpoint (Recommended)

```python
from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.db import get_db

@router.get("/users/{user_id}")
async def get_user(
    user_id: str,
    db: AsyncSession = Depends(get_db)
):
    user = await db.get(User, user_id)
    return user

@router.post("/users")
async def create_user(
    data: UserCreate,
    db: AsyncSession = Depends(get_db)
):
    user = User(**data.dict())
    db.add(user)
    return user  # Auto-commits
```

### 2. Context Manager

```python
from app.db import get_session
from sqlalchemy import select

# Query
async with get_session() as session:
    result = await session.execute(
        select(User).where(User.email == "test@example.com")
    )
    user = result.scalar_one_or_none()

# Create
async with get_session() as session:
    user = User(email="test@example.com", ...)
    session.add(user)
    # Auto-commits on exit
```

### 3. Transactions

```python
from app.db import transaction

# Multiple operations atomically
async with transaction() as session:
    user = User(email="test@example.com", ...)
    session.add(user)
    await session.flush()  # Get user.id
    
    subscription = Subscription(user_id=user.id, ...)
    session.add(subscription)
    # Both committed together
```

### 4. Transaction Helper

```python
from app.db.session import execute_in_transaction

async def create_user_with_sub(session, email):
    user = User(email=email, ...)
    session.add(user)
    await session.flush()
    
    sub = Subscription(user_id=user.id, ...)
    session.add(sub)
    return user

user = await execute_in_transaction(
    create_user_with_sub,
    email="test@example.com"
)
```

## Common Queries

### Get by ID

```python
async with get_session() as session:
    user = await session.get(User, user_id)
    if not user:
        raise UserNotFoundError(user_id)
```

### Get One by Filter

```python
from sqlalchemy import select

async with get_session() as session:
    result = await session.execute(
        select(User).where(User.email == email)
    )
    user = result.scalar_one_or_none()
```

### Get Many

```python
async with get_session() as session:
    result = await session.execute(
        select(User).where(User.is_active == True)
    )
    users = result.scalars().all()
```

### Get with Pagination

```python
async with get_session() as session:
    result = await session.execute(
        select(User)
        .offset(skip)
        .limit(limit)
    )
    users = result.scalars().all()
```

### Count

```python
from sqlalchemy import func, select

async with get_session() as session:
    result = await session.execute(
        select(func.count()).select_from(User)
    )
    count = result.scalar()
```

### Create

```python
async with get_session() as session:
    user = User(email="test@example.com", ...)
    session.add(user)
    await session.flush()  # Get generated ID
    user_id = user.id
```

### Update

```python
async with get_session() as session:
    user = await session.get(User, user_id)
    user.full_name = "New Name"
    # Auto-commits on exit
```

### Delete

```python
async with get_session() as session:
    user = await session.get(User, user_id)
    await session.delete(user)
    # Auto-commits on exit
```

### Bulk Create

```python
async with get_session() as session:
    users = [
        User(email=f"user{i}@example.com", ...)
        for i in range(100)
    ]
    session.add_all(users)
```

## Relationships

### Load Related Data

```python
from sqlalchemy.orm import selectinload

async with get_session() as session:
    result = await session.execute(
        select(User)
        .options(selectinload(User.interviews))
        .where(User.id == user_id)
    )
    user = result.scalar_one()
    # user.interviews is loaded
```

### Join Query

```python
async with get_session() as session:
    result = await session.execute(
        select(Interview)
        .join(User)
        .where(User.email == "test@example.com")
    )
    interviews = result.scalars().all()
```

## Raw SQL

```python
from sqlalchemy import text

async with get_session() as session:
    result = await session.execute(
        text("SELECT * FROM users WHERE email = :email"),
        {"email": "test@example.com"}
    )
    rows = result.fetchall()
```

## Error Handling

### Auto-Rollback

```python
# Context manager handles rollback automatically
try:
    async with get_session() as session:
        user = User(email="duplicate@example.com")
        session.add(user)
        # If error occurs, auto-rolls back
except DatabaseError as e:
    # Handle error
    logger.error(f"Database error: {e}")
```

### Manual Rollback

```python
async with get_session() as session:
    try:
        user = User(...)
        session.add(user)
        await session.flush()
        
        # Some operation that might fail
        risky_operation()
        
    except Exception:
        # Context manager will rollback
        raise
```

## Monitoring

### Pool Status

```python
from app.db import get_pool_status

status = get_pool_status()
print(f"Pool size: {status['pool_size']}")
print(f"Checked out: {status['checked_out']}")
print(f"Available: {status['checked_in']}")
```

### Health Check

```python
from app.db import check_db_health

is_healthy = await check_db_health()
if not is_healthy:
    # Alert or take action
    pass
```

### Reset Pool

```python
from app.db import reset_pool

# If connection issues
await reset_pool()
```

## Initialization

### Startup

```python
from app.db import init_db
from app.db.init_db import init_database

@app.on_event("startup")
async def startup():
    # Test connection
    await init_db()
    
    # Dev only: Create tables and seed
    if settings.is_development():
        await init_database(
            create_tables_if_missing=True,
            seed_data=True
        )
```

### Shutdown

```python
from app.db import close_db

@app.on_event("shutdown")
async def shutdown():
    await close_db()
```

## Testing

### Test with Session

```python
import pytest
from app.db import get_session

@pytest.mark.asyncio
async def test_create_user():
    async with get_session() as session:
        user = User(email="test@example.com", ...)
        session.add(user)
        await session.flush()
        
        assert user.id is not None
```

### Test with Dependency

```python
from app.db import get_db

@pytest.mark.asyncio
async def test_endpoint():
    async for session in get_db():
        user = User(...)
        session.add(user)
        
        # Test logic
        assert user.email == "test@example.com"
```

## Best Practices

### ✅ DO

```python
# Use dependency injection in FastAPI
@router.get("/users")
async def get_users(db: AsyncSession = Depends(get_db)):
    ...

# Use context managers
async with get_session() as session:
    ...

# Use transactions for multiple operations
async with transaction() as session:
    ...

# Flush to get generated IDs
session.add(user)
await session.flush()
user_id = user.id

# Load relationships explicitly
.options(selectinload(User.interviews))
```

### ❌ DON'T

```python
# Don't create sessions manually
session = session_factory()  # Bad

# Don't forget to close
# Context managers handle this

# Don't use separate sessions for related operations
async with get_session() as s1:
    user = User(...)
    s1.add(user)

async with get_session() as s2:
    sub = Subscription(user_id=user.id, ...)  # Bad
    s2.add(sub)

# Don't access lazy-loaded relationships
user.interviews  # Might cause issues
# Use selectinload instead
```

## Common Issues

### Issue: "Object is not bound to a session"

```python
# ❌ Bad - object used outside session
async with get_session() as session:
    user = await session.get(User, user_id)

print(user.email)  # Might fail

# ✅ Good - access data inside session
async with get_session() as session:
    user = await session.get(User, user_id)
    email = user.email

print(email)  # OK
```

### Issue: "Pool limit reached"

```python
# Check pool status
status = get_pool_status()
if status['checked_out'] >= status['pool_size']:
    # Increase pool size in config
    # Or reset pool
    await reset_pool()
```

### Issue: "Connection closed"

```python
# Use pool_pre_ping (already enabled)
# Or reset pool
await reset_pool()
```

## Configuration

```python
# .env file
DATABASE_URL=postgresql+asyncpg://user:pass@localhost/db
DATABASE_POOL_SIZE=5
DATABASE_MAX_OVERFLOW=10
DATABASE_ECHO=False

# Access in code
from app.core.config import settings
print(settings.DATABASE_URL)
```

## Useful Imports

```python
# Session management
from app.db import get_db, get_session, transaction

# Models
from app.models import User, Interview, Question

# SQLAlchemy
from sqlalchemy import select, func, text
from sqlalchemy.orm import selectinload, joinedload
from sqlalchemy.ext.asyncio import AsyncSession

# Exceptions
from app.core.exceptions import DatabaseError, UserNotFoundError
```
