# Repository Pattern Quick Reference

## Quick Start

```python
from app.repositories.base import BaseRepository
from app.models import User
from app.schemas.user import UserCreate, UserUpdate
from sqlalchemy.ext.asyncio import AsyncSession

# Create repository class
class UserRepository(BaseRepository[User, UserCreate, UserUpdate]):
    def __init__(self, session: AsyncSession):
        super().__init__(User, session)

# Use in endpoint
from fastapi import Depends
from app.db import get_db

@router.get("/users/{user_id}")
async def get_user(
    user_id: str,
    db: AsyncSession = Depends(get_db)
):
    repo = UserRepository(db)
    return await repo.get_or_404(user_id)
```

## CRUD Operations

### Create

```python
# Create single record
user_data = UserCreate(email="test@example.com", ...)
user = await repo.create(user_data)

# Create with dict
user = await repo.create({"email": "test@example.com", ...})

# Create without committing
user = await repo.create(user_data, commit=False)
await repo.flush()  # Get ID
user_id = user.id
await repo.commit()  # Commit later

# Create many
users_data = [UserCreate(...), UserCreate(...)]
users = await repo.create_many(users_data)
```

### Read

```python
# Get by ID
user = await repo.get(user_id)
if not user:
    raise HTTPException(status_code=404)

# Get by ID or raise 404
user = await repo.get_or_404(user_id)

# Get by filters
user = await repo.get_by(email="test@example.com")

# Get multiple with pagination
users = await repo.get_multi(skip=0, limit=10)

# Get with filters
active_users = await repo.get_multi(is_active=True, limit=10)

# Get all (use with caution)
all_users = await repo.get_all()

# Count
total = await repo.count()
active_count = await repo.count(is_active=True)

# Check existence
exists = await repo.exists(email="test@example.com")
```

### Update

```python
# Update existing object
user = await repo.get(user_id)
update_data = UserUpdate(full_name="New Name")
user = await repo.update(db_obj=user, obj_in=update_data)

# Update with dict
user = await repo.update(db_obj=user, obj_in={"full_name": "New Name"})

# Update by ID
user = await repo.update_by_id(user_id, update_data)
if not user:
    raise HTTPException(status_code=404)

# Update without committing
user = await repo.update(db_obj=user, obj_in=update_data, commit=False)
await repo.commit()
```

### Delete

```python
# Delete existing object
user = await repo.get(user_id)
await repo.delete(db_obj=user)

# Delete by ID
user = await repo.delete_by_id(user_id)
if not user:
    raise HTTPException(status_code=404)

# Delete many
user_ids = [id1, id2, id3]
deleted_count = await repo.delete_many(user_ids)
print(f"Deleted {deleted_count} users")
```

## Pagination

```python
# Basic pagination
result = await repo.paginate(page=1, page_size=10)

# With filters
result = await repo.paginate(
    page=2,
    page_size=20,
    is_active=True
)

# Access result
items = result["items"]          # List of items
total = result["total"]          # Total count
page = result["page"]            # Current page
page_size = result["page_size"]  # Items per page
total_pages = result["total_pages"]  # Total pages
has_next = result["has_next"]    # Has next page
has_prev = result["has_prev"]    # Has previous page

# In endpoint
@router.get("/users")
async def list_users(
    page: int = 1,
    page_size: int = 10,
    db: AsyncSession = Depends(get_db)
):
    repo = UserRepository(db)
    return await repo.paginate(page=page, page_size=page_size)
```

## Filtering

```python
# Single filter
users = await repo.get_multi(is_active=True)

# Multiple filters
users = await repo.get_multi(
    is_active=True,
    is_superuser=False,
    limit=10
)

# Count with filters
count = await repo.count(is_active=True)

# Exists with filters
exists = await repo.exists(
    email="test@example.com",
    is_active=True
)
```

## Transaction Control

```python
# Manual commit
user = await repo.create(user_data, commit=False)
subscription = await sub_repo.create(sub_data, commit=False)
await repo.commit()  # Commit both

# Manual rollback
try:
    user = await repo.create(user_data, commit=False)
    # Some operation that might fail
    risky_operation()
    await repo.commit()
except Exception:
    await repo.rollback()
    raise

# Flush (get ID without committing)
user = await repo.create(user_data, commit=False)
await repo.flush()
user_id = user.id  # ID is available

# Refresh
user = await repo.refresh(user)
```

## Custom Repository

```python
class UserRepository(BaseRepository[User, UserCreate, UserUpdate]):
    def __init__(self, session: AsyncSession):
        super().__init__(User, session)
    
    # Add custom methods
    async def get_by_email(self, email: str) -> Optional[User]:
        """Get user by email."""
        return await self.get_by(email=email)
    
    async def get_active_users(self) -> list[User]:
        """Get all active users."""
        return await self.get_multi(is_active=True)
    
    async def search_by_name(self, name: str) -> list[User]:
        """Search users by name (case-insensitive)."""
        from sqlalchemy import select
        
        query = select(User).where(
            User.full_name.ilike(f"%{name}%")
        )
        result = await self.session.execute(query)
        return list(result.scalars().all())
    
    async def get_superusers(self) -> list[User]:
        """Get all superusers."""
        return await self.get_multi(is_superuser=True)
```

## FastAPI Integration

### Basic Endpoint

```python
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from app.db import get_db

router = APIRouter()

@router.post("/users", response_model=UserResponse)
async def create_user(
    user_data: UserCreate,
    db: AsyncSession = Depends(get_db)
):
    repo = UserRepository(db)
    
    # Check if email exists
    if await repo.exists(email=user_data.email):
        raise HTTPException(status_code=400, detail="Email already exists")
    
    user = await repo.create(user_data)
    return user

@router.get("/users/{user_id}", response_model=UserResponse)
async def get_user(
    user_id: str,
    db: AsyncSession = Depends(get_db)
):
    repo = UserRepository(db)
    return await repo.get_or_404(user_id)

@router.get("/users", response_model=PaginatedResponse)
async def list_users(
    page: int = 1,
    page_size: int = 10,
    is_active: bool | None = None,
    db: AsyncSession = Depends(get_db)
):
    repo = UserRepository(db)
    
    filters = {}
    if is_active is not None:
        filters["is_active"] = is_active
    
    return await repo.paginate(page=page, page_size=page_size, **filters)

@router.put("/users/{user_id}", response_model=UserResponse)
async def update_user(
    user_id: str,
    user_data: UserUpdate,
    db: AsyncSession = Depends(get_db)
):
    repo = UserRepository(db)
    
    user = await repo.update_by_id(user_id, user_data)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    return user

@router.delete("/users/{user_id}")
async def delete_user(
    user_id: str,
    db: AsyncSession = Depends(get_db)
):
    repo = UserRepository(db)
    
    user = await repo.delete_by_id(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    return {"message": "User deleted successfully"}
```

### With Dependencies

```python
# Create dependency for repository
def get_user_repository(
    db: AsyncSession = Depends(get_db)
) -> UserRepository:
    return UserRepository(db)

# Use in endpoint
@router.get("/users/{user_id}")
async def get_user(
    user_id: str,
    repo: UserRepository = Depends(get_user_repository)
):
    return await repo.get_or_404(user_id)
```

## Common Patterns

### Check Before Create

```python
# Check if email exists
if await repo.exists(email=user_data.email):
    raise HTTPException(status_code=400, detail="Email already exists")

user = await repo.create(user_data)
```

### Atomic Operations

```python
# Create user and subscription atomically
user = await user_repo.create(user_data, commit=False)
await user_repo.flush()  # Get user.id

subscription = await sub_repo.create(
    SubscriptionCreate(user_id=user.id, ...),
    commit=False
)

await user_repo.commit()  # Commit both
```

### Soft Delete

```python
# Instead of deleting, mark as inactive
user = await repo.get(user_id)
user = await repo.update(
    db_obj=user,
    obj_in={"is_active": False}
)
```

### Bulk Operations

```python
# Create many users
users_data = [
    UserCreate(email=f"user{i}@example.com", ...)
    for i in range(100)
]
users = await repo.create_many(users_data)

# Delete many users
user_ids = [user.id for user in users_to_delete]
deleted_count = await repo.delete_many(user_ids)
```

## Error Handling

```python
from app.core.exceptions import NotFoundError

# Using get_or_404
try:
    user = await repo.get_or_404(user_id)
except NotFoundError as e:
    raise HTTPException(status_code=404, detail=str(e))

# Manual check
user = await repo.get(user_id)
if not user:
    raise HTTPException(status_code=404, detail="User not found")

# Check before update
user = await repo.update_by_id(user_id, update_data)
if not user:
    raise HTTPException(status_code=404, detail="User not found")
```

## Best Practices

### ✅ DO

```python
# Create dedicated repository classes
class UserRepository(BaseRepository[User, UserCreate, UserUpdate]):
    ...

# Use get_or_404 when you expect the record
user = await repo.get_or_404(user_id)

# Control transactions for related operations
user = await user_repo.create(user_data, commit=False)
subscription = await sub_repo.create(sub_data, commit=False)
await user_repo.commit()

# Use pagination for large datasets
result = await repo.paginate(page=page, page_size=10)

# Check existence before creating
if await repo.exists(email=email):
    raise HTTPException(status_code=400)
```

### ❌ DON'T

```python
# Don't use BaseRepository directly
repo = BaseRepository(User, session)  # No type safety

# Don't get all records from large tables
users = await repo.get_all()  # Might be huge

# Don't assume record exists
user = await repo.get(user_id)
print(user.email)  # Might fail if None

# Don't commit separately for related operations
user = await user_repo.create(user_data)  # Commits
subscription = await sub_repo.create(sub_data)  # Commits
# Not atomic
```

## Type Hints

```python
from typing import Optional

class UserRepository(BaseRepository[User, UserCreate, UserUpdate]):
    async def get_by_email(self, email: str) -> Optional[User]:
        return await self.get_by(email=email)
    
    async def get_active_users(
        self,
        skip: int = 0,
        limit: int = 100
    ) -> list[User]:
        return await self.get_multi(
            skip=skip,
            limit=limit,
            is_active=True
        )
```

## Testing

```python
from unittest.mock import AsyncMock
import pytest

@pytest.fixture
def mock_session():
    return AsyncMock(spec=AsyncSession)

@pytest.fixture
def user_repo(mock_session):
    return UserRepository(mock_session)

@pytest.mark.asyncio
async def test_create_user(user_repo, mock_session):
    user_data = UserCreate(email="test@example.com", ...)
    
    mock_session.commit = AsyncMock()
    mock_session.refresh = AsyncMock()
    
    user = await user_repo.create(user_data)
    
    mock_session.add.assert_called_once()
    mock_session.commit.assert_called_once()
```

## Summary

**Key Methods:**
- `create()`, `create_many()` - Create records
- `get()`, `get_or_404()`, `get_by()`, `get_multi()` - Read records
- `update()`, `update_by_id()` - Update records
- `delete()`, `delete_by_id()`, `delete_many()` - Delete records
- `paginate()` - Advanced pagination
- `count()`, `exists()` - Utility methods
- `commit()`, `rollback()`, `flush()`, `refresh()` - Transaction control

**Remember:**
- Use type hints for clarity
- Handle not found cases
- Control transactions for related operations
- Use pagination for large datasets
- Create custom methods for common queries
