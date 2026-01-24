# Security & Configuration Quick Reference

## Quick Start

```python
# Import what you need
from app.core.config import settings
from app.core.security import (
    create_token_pair,
    decode_token,
    hash_password,
    verify_password,
    validate_password_strength,
)
from app.core.exceptions import (
    InvalidCredentialsError,
    UserNotFoundError,
    WeakPasswordError,
)
```

## Configuration

### Access Settings

```python
# Database
db_url = settings.DATABASE_URL
pool_size = settings.DATABASE_POOL_SIZE

# JWT
token_expire = settings.ACCESS_TOKEN_EXPIRE_MINUTES
algorithm = settings.ALGORITHM

# Environment checks
if settings.is_production():
    # Production code
    pass

if settings.is_development():
    # Development code
    pass
```

### Environment Variables (.env)

```bash
# Required
SECRET_KEY=your-32-character-secret-key-here
DATABASE_URL=postgresql+asyncpg://user:pass@localhost/db

# Optional (with defaults)
DEBUG=False
ENVIRONMENT=development
ACCESS_TOKEN_EXPIRE_MINUTES=30
REFRESH_TOKEN_EXPIRE_DAYS=7
PASSWORD_MIN_LENGTH=8
BCRYPT_ROUNDS=12
```

## Authentication

### User Registration

```python
# 1. Validate password
is_valid, errors = validate_password_strength(password)
if not is_valid:
    raise WeakPasswordError(errors=errors)

# 2. Hash password
hashed_password = hash_password(password)

# 3. Create user
user = User(
    email=email,
    hashed_password=hashed_password,
    full_name=full_name,
)
```

### User Login

```python
# 1. Get user from database
user = await get_user_by_email(email)
if not user:
    raise UserNotFoundError(identifier=email)

# 2. Verify password
if not verify_password(password, user.hashed_password):
    raise InvalidCredentialsError()

# 3. Check if user is active
if not user.is_active:
    raise InactiveUserError()

# 4. Create tokens
tokens = create_token_pair(
    subject=str(user.id),
    scopes=["read", "write"],
    additional_claims={
        "email": user.email,
        "is_superuser": user.is_superuser,
    }
)

# 5. Return tokens
return {
    "access_token": tokens.access_token,
    "refresh_token": tokens.refresh_token,
    "token_type": "bearer",
}
```

### Token Validation

```python
from app.core.security import decode_token, TokenType

# Decode and validate token
try:
    token_data = decode_token(access_token, TokenType.ACCESS)
    user_id = token_data.sub
    scopes = token_data.scopes
    
    # Get user
    user = await get_user_by_id(user_id)
    if not user:
        raise UserNotFoundError(identifier=user_id)
    
    return user
    
except JWTError:
    raise InvalidTokenError()
```

### Refresh Token

```python
# 1. Validate refresh token
try:
    token_data = decode_token(refresh_token, TokenType.REFRESH)
    user_id = token_data.sub
except JWTError:
    raise InvalidTokenError()

# 2. Get user
user = await get_user_by_id(user_id)
if not user or not user.is_active:
    raise InvalidCredentialsError()

# 3. Create new token pair
tokens = create_token_pair(subject=str(user.id))

return tokens
```

## Password Management

### Validate Password Strength

```python
password = "user_input_password"

is_valid, errors = validate_password_strength(password)

if not is_valid:
    # errors = [
    #     "Password must be at least 8 characters",
    #     "Password must contain at least one uppercase letter",
    #     ...
    # ]
    raise WeakPasswordError(errors=errors)
```

### Hash Password

```python
# Hash a password
hashed = hash_password("MySecurePassword123!")

# Store hashed password in database
user.hashed_password = hashed
```

### Verify Password

```python
# Get user from database
user = await get_user_by_email(email)

# Verify password
if verify_password(plain_password, user.hashed_password):
    # Password correct
    pass
else:
    # Password incorrect
    raise InvalidCredentialsError()
```

## Exception Handling

### Raise Exceptions

```python
# Authentication errors (401)
raise InvalidCredentialsError()
raise TokenExpiredError()
raise InvalidTokenError()
raise InactiveUserError()

# Authorization errors (403)
raise InsufficientPermissionsError(required_permission="admin")
raise ResourceOwnershipError(resource_type="interview")

# Validation errors (422)
raise WeakPasswordError(errors=["Too short"])
raise InvalidEmailError(email="invalid")
raise DuplicateEmailError(email="test@example.com")

# Not found errors (404)
raise UserNotFoundError(identifier="user123")
raise InterviewNotFoundError(identifier="interview123")

# Business logic errors (400)
raise QuotaExceededError(resource="interviews", limit=10)
raise FeatureNotAvailableError(feature="AI Feedback", required_plan="Pro")
```

### Handle Exceptions

```python
from fastapi import HTTPException
from app.core.exceptions import AppException

try:
    # Your code
    pass
except AppException as e:
    # All custom exceptions have:
    # - message: str
    # - status_code: int
    # - details: dict
    raise HTTPException(
        status_code=e.status_code,
        detail={
            "message": e.message,
            "details": e.details,
        }
    )
```

## JWT Tokens

### Create Access Token

```python
from app.core.security import create_access_token
from datetime import timedelta

# Default expiration (30 minutes)
token = create_access_token(subject="user123")

# Custom expiration
token = create_access_token(
    subject="user123",
    expires_delta=timedelta(hours=1)
)

# With scopes
token = create_access_token(
    subject="user123",
    scopes=["read", "write", "admin"]
)

# With additional claims
token = create_access_token(
    subject="user123",
    additional_claims={
        "email": "user@example.com",
        "is_superuser": True,
    }
)
```

### Create Token Pair

```python
from app.core.security import create_token_pair

# Create both access and refresh tokens
tokens = create_token_pair(
    subject="user123",
    scopes=["read", "write"],
    additional_claims={"email": "user@example.com"}
)

# Access the tokens
access_token = tokens.access_token
refresh_token = tokens.refresh_token
token_type = tokens.token_type  # "bearer"
expires_in = tokens.expires_in  # seconds
```

### Decode Token

```python
from app.core.security import decode_token, TokenType
from jose import JWTError

try:
    token_data = decode_token(token, TokenType.ACCESS)
    
    # Access token data
    user_id = token_data.sub
    token_type = token_data.type
    scopes = token_data.scopes
    email = token_data.email
    is_superuser = token_data.is_superuser
    
except JWTError:
    # Invalid or expired token
    raise InvalidTokenError()
```

### Verify Token (Simple)

```python
from app.core.security import verify_token, TokenType

# Returns user_id if valid, None if invalid
user_id = verify_token(token, TokenType.ACCESS)

if user_id:
    # Token is valid
    pass
else:
    # Token is invalid or expired
    raise InvalidTokenError()
```

## Security Utilities

### Generate Secure Token

```python
from app.core.security import generate_secure_token

# For email verification, password reset, etc.
token = generate_secure_token()  # 32 characters
token = generate_secure_token(length=64)  # Custom length
```

### Constant Time Comparison

```python
from app.core.security import constant_time_compare

# Prevent timing attacks
if constant_time_compare(user_token, expected_token):
    # Tokens match
    pass
```

## Future: OAuth Integration

### Configuration

```python
# In .env
GOOGLE_CLIENT_ID=your-google-client-id
GOOGLE_CLIENT_SECRET=your-google-client-secret
OAUTH_REDIRECT_URI=https://yourapp.com/auth/callback
```

### Create OAuth Token

```python
from app.core.security import create_oauth_token, AuthProvider

# After OAuth verification
token = create_oauth_token(
    provider=AuthProvider.GOOGLE,
    provider_user_id="google_user_123",
    user_id="internal_user_123",
    email="user@example.com",
)
```

## Future: Multi-Factor Authentication

### Configuration

```python
# In .env
MFA_ENABLED=true
MFA_ISSUER_NAME=Interview Prep Platform
```

### Token Type

```python
from app.core.security import TokenType

# MFA token type already defined
TokenType.MFA  # "mfa"
```

## Common Patterns

### FastAPI Dependency for Auth

```python
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from app.core.security import decode_token, TokenType
from app.core.exceptions import InvalidTokenError

security = HTTPBearer()

async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security)
) -> User:
    """Get current authenticated user."""
    token = credentials.credentials
    
    try:
        token_data = decode_token(token, TokenType.ACCESS)
        user_id = token_data.sub
    except:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials",
        )
    
    user = await get_user_by_id(user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
        )
    
    return user

# Use in endpoints
@router.get("/me")
async def get_me(current_user: User = Depends(get_current_user)):
    return current_user
```

### Check Permissions

```python
from app.core.exceptions import InsufficientPermissionsError

def require_permission(user: User, permission: str):
    """Check if user has required permission."""
    if not user.is_superuser and permission not in user.permissions:
        raise InsufficientPermissionsError(required_permission=permission)

# Usage
@router.delete("/interviews/{id}")
async def delete_interview(
    id: str,
    current_user: User = Depends(get_current_user)
):
    require_permission(current_user, "delete_interview")
    # Delete interview
```

### Check Resource Ownership

```python
from app.core.exceptions import ResourceOwnershipError

async def check_interview_ownership(interview_id: str, user_id: str):
    """Check if user owns the interview."""
    interview = await get_interview(interview_id)
    if interview.user_id != user_id:
        raise ResourceOwnershipError(resource_type="interview")
    return interview

# Usage
@router.put("/interviews/{id}")
async def update_interview(
    id: str,
    data: InterviewUpdate,
    current_user: User = Depends(get_current_user)
):
    interview = await check_interview_ownership(id, current_user.id)
    # Update interview
```

## Testing

### Test Configuration

```python
from app.core.config import Settings

def test_config():
    settings = Settings(
        SECRET_KEY="a" * 32,
        ENVIRONMENT="development",
    )
    assert settings.SECRET_KEY == "a" * 32
```

### Test JWT

```python
from app.core.security import create_access_token, decode_token, TokenType

def test_jwt():
    token = create_access_token(subject="user123")
    token_data = decode_token(token, TokenType.ACCESS)
    assert token_data.sub == "user123"
```

### Test Exceptions

```python
from app.core.exceptions import UserNotFoundError

def test_exception():
    error = UserNotFoundError(identifier="user123")
    assert error.status_code == 404
    assert "user123" in str(error)
```

## Best Practices

1. **Always validate passwords** before hashing
2. **Use token pairs** (access + refresh) for better security
3. **Check token type** when decoding
4. **Use custom exceptions** for better error handling
5. **Validate user is active** after token validation
6. **Use constant-time comparison** for sensitive data
7. **Configure strong secret keys** (32+ characters)
8. **Enable HTTPS** in production
9. **Set secure cookie flags** in production
10. **Implement rate limiting** for auth endpoints
