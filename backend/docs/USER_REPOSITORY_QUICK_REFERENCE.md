# User Repository Quick Reference

Quick reference guide for using the `UserRepository` in the AI Interview Prep Platform.

---

## 📦 Import

```python
from app.repositories import User Repository
from app.schemas.user import UserCreate, UserUpdate
from app.db import get_session
```

---

## 🎯 Common Operations

### Create a User

```python
async with get_session() as session:
    repo = UserRepository(session)
    
    user_data = UserCreate(
        email="user@example.com",
        password="SecurePass123!",
        password_confirm="SecurePass123!",
        full_name="John Doe"
    )
    
    user = await repo.create_user(user_data)
    # Password is automatically hashed
    # Email uniqueness is validated
```

### Get User by Email

```python
# Case-insensitive search
user = await repo.get_by_email("USER@EXAMPLE.COM")

if user:
    print(f"Found: {user.full_name}")
else:
    print("User not found")
```

### Check if Email Exists

```python
if await repo.email_exists("test@example.com"):
    raise ValueError("Email already registered")
```

### Update Profile

```python
update_data = UserUpdate(
    full_name="John Smith"
)

user = await repo.update_profile(user_id, update_data)
```

### Update Password

```python
# Password is automatically hashed
user = await repo.update_password(
    user_id,
    new_password="NewSecurePass123!"
)
```

### Soft Delete

```python
# Mark user as inactive (preserves data)
user = await repo.soft_delete(user_id)

# User can be restored later
user = await repo.restore_user(user_id)
```

---

## 🔍 Queries

### Get Active Users

```python
# With pagination
active_users = await repo.get_active_users(
    skip=0,
    limit=50
)

# Count active users
count = await repo.count_active_users()
```

### Get Superusers

```python
admins = await repo.get_superusers(limit=10)

# Check if user is superuser
is_admin = await repo.is_superuser(user_id)
```

### Get Statistics

```python
stats = await repo.get_user_statistics()

print(f"Total: {stats['total']}")
print(f"Active: {stats['active']}")
print(f"Inactive: {stats['inactive']}")
print(f"Superusers: {stats['superusers']}")
print(f"Regular: {stats['regular_users']}")
```

---

## 🔐 Authentication Integration

### Registration

```python
class AuthService:
    def __init__(self, session: AsyncSession):
        self.user_repo = UserRepository(session)
    
    async def register(self, user_data: UserCreate) -> User:
        # Email uniqueness is automatically validated
        # Password is automatically hashed
        return await self.user_repo.create_user(user_data)
```

### Login

```python
async def login(self, email: str, password: str) -> User:
    user = await self.user_repo.get_by_email(email)
    
    if not user or not user.is_active:
        raise InvalidCredentialsError()
    
    if not verify_password(password, user.hashed_password):
        raise InvalidCredentialsError()
    
    return user
```

---

## 📋 Method Reference

### User Creation
- **`create_user(user_data, commit=True)`** - Create user with hashed password

### Email Queries
- **`get_by_email(email)`** - Get user by email (case-insensitive)
- **`email_exists(email)`** - Check if email exists

### Active Users
- **`get_active_users(skip=0, limit=100)`** - Get active users
- **`count_active_users()`** - Count active users

### Soft Delete
- **`soft_delete(user_id, commit=True)`** - Mark as inactive
- **`restore_user(user_id, commit=True)`** - Restore inactive user

### Superusers
- **`get_superusers(skip=0, limit=100)`** - Get superusers
- **`is_superuser(user_id)`** - Check if superuser

### Profile Management
- **`update_profile(user_id, profile_data, commit=True)`** - Update profile
- **`update_password(user_id, new_password, commit=True)`** - Update password

### Statistics
- **`get_user_statistics()`** - Get user counts

---

## 🔒 Security Features

1. **Automatic Password Hashing**
   ```python
   # Password is hashed before storage
   user = await repo.create_user(user_data)
   # user.hashed_password = "$2b$12$..."
   ```

2. **Email Uniqueness**
   ```python
   # Raises ValueError if email exists
   try:
       user = await repo.create_user(user_data)
   except ValueError as e:
       print(f"Error: {e}")
   ```

3. **Case-Insensitive Email Search**
   ```python
   # All of these find the same user
   await repo.get_by_email("test@example.com")
   await repo.get_by_email("TEST@EXAMPLE.COM")
   await repo.get_by_email("Test@Example.Com")
   ```

4. **Soft Delete Pattern**
   ```python
   # Data is preserved
   await repo.soft_delete(user_id)
   
   # Can be recovered
   await repo.restore_user(user_id)
   ```

---

## ⚡ Transaction Control

All methods support `commit` parameter for transaction control:

```python
# Auto-commit (default)
user = await repo.create_user(user_data, commit=True)

# Manual commit (for batch operations)
user1 = await repo.create_user(data1, commit=False)
user2 = await repo.create_user(data2, commit=False)
await session.commit()
```

---

## 🧪 Testing

### Unit Test Example

```python
@pytest.mark.asyncio
async def test_create_user(mock_session):
    repo = UserRepository(mock_session)
    
    user_data = UserCreate(
        email="test@example.com",
        password="SecurePass123!",
        password_confirm="SecurePass123!",
        full_name="Test User"
    )
    
    user = await repo.create_user(user_data)
    
    assert user.email == "test@example.com"
    assert user.hashed_password != "SecurePass123!"
```

---

## 💡 Best Practices

1. **Always use get_by_email for lookups**
   ```python
   # Good - case-insensitive
   user = await repo.get_by_email(email)
   
   # Avoid - case-sensitive
   user = await repo.get(email=email)
   ```

2. **Check email existence before creation**
   ```python
   if await repo.email_exists(email):
       raise EmailAlreadyExistsError()
   
   user = await repo.create_user(user_data)
   ```

3. **Use soft delete for user accounts**
   ```python
   # Good - preserves data
   await repo.soft_delete(user_id)
   
   # Avoid - permanent deletion
   await repo.delete(db_obj=user)
   ```

4. **Batch operations with manual commit**
   ```python
   for user_data in bulk_users:
       await repo.create_user(user_data, commit=False)
   
   await session.commit()
   ```

---

## 🔗 Related Documentation

- **Base Repository**: `docs/REPOSITORY_QUICK_REFERENCE.md`
- **User Model**: `app/models/user.py`
- **User Schemas**: `app/schemas/user.py`
- **Security**: `docs/SECURITY_QUICK_REFERENCE.md`
- **Task Documentation**: `docs/TASK_2.1_COMPLETE.md`

---

## ❓ Common Issues

### Issue: "Email already exists"

```python
# Problem
user = await repo.create_user(user_data)
# ValueError: Email test@example.com already exists

# Solution
if not await repo.email_exists(email):
    user = await repo.create_user(user_data)
else:
    # Handle duplicate email
    pass
```

### Issue: User not found

```python
# Problem
user = await repo.update_profile(user_id, update_data)
# user is None

# Solution
user = await repo.get(user_id)
if not user:
    raise NotFoundError("User", user_id)

user = await repo.update_profile(user_id, update_data)
```

### Issue: Password not hashing

```python
# Problem - using base create instead of create_user
user = await repo.create(user_data)  # ❌ Password NOT hashed

# Solution - use create_user
user = await repo.create_user(user_data)  # ✅ Password hashed
```

---

**Quick Reference for UserRepository - AI Interview Prep Platform**
