"""Security utilities for authentication and authorization.

This module provides:
- JWT token creation and validation
- Password hashing and verification with bcrypt
- Extensible authentication framework for future auth methods (OAuth, MFA, etc.)
- Security utilities and helpers
"""

from datetime import datetime, timedelta, timezone
from enum import Enum
from typing import Any, Optional

from jose import JWTError, jwt
from passlib.context import CryptContext
from pydantic import BaseModel, Field

from app.core.config import settings


# ============================================================================
# Password Hashing
# ============================================================================

# Bcrypt context for password hashing
pwd_context = CryptContext(
    schemes=["bcrypt"],
    deprecated="auto",
    bcrypt__rounds=settings.BCRYPT_ROUNDS,
)


def hash_password(password: str) -> str:
    """
    Hash a password using bcrypt.
    
    Args:
        password: Plain text password to hash
        
    Returns:
        Hashed password string
        
    Example:
        >>> hashed = hash_password("MySecurePassword123!")
        >>> verify_password("MySecurePassword123!", hashed)
        True
    """
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    Verify a password against a hash.
    
    Args:
        plain_password: Plain text password to verify
        hashed_password: Hashed password to compare against
        
    Returns:
        True if password matches, False otherwise
        
    Example:
        >>> hashed = hash_password("password123")
        >>> verify_password("password123", hashed)
        True
        >>> verify_password("wrongpassword", hashed)
        False
    """
    return pwd_context.verify(plain_password, hashed_password)


def validate_password_strength(password: str) -> tuple[bool, list[str]]:
    """
    Validate password meets security requirements.
    
    Args:
        password: Password to validate
        
    Returns:
        Tuple of (is_valid, list of error messages)
        
    Example:
        >>> validate_password_strength("weak")
        (False, ['Password must be at least 8 characters', ...])
        >>> validate_password_strength("StrongPass123!")
        (True, [])
    """
    errors = []
    
    if len(password) < settings.PASSWORD_MIN_LENGTH:
        errors.append(f"Password must be at least {settings.PASSWORD_MIN_LENGTH} characters")
    
    if settings.PASSWORD_REQUIRE_UPPERCASE and not any(c.isupper() for c in password):
        errors.append("Password must contain at least one uppercase letter")
    
    if settings.PASSWORD_REQUIRE_LOWERCASE and not any(c.islower() for c in password):
        errors.append("Password must contain at least one lowercase letter")
    
    if settings.PASSWORD_REQUIRE_DIGITS and not any(c.isdigit() for c in password):
        errors.append("Password must contain at least one digit")
    
    if settings.PASSWORD_REQUIRE_SPECIAL:
        special_chars = "!@#$%^&*()_+-=[]{}|;:,.<>?"
        if not any(c in special_chars for c in password):
            errors.append("Password must contain at least one special character")
    
    return len(errors) == 0, errors


# ============================================================================
# JWT Token Management
# ============================================================================

class TokenType(str, Enum):
    """Token types for different authentication purposes."""
    ACCESS = "access"
    REFRESH = "refresh"
    EMAIL_VERIFICATION = "email_verification"
    PASSWORD_RESET = "password_reset"
    MFA = "mfa"  # For future multi-factor authentication


class TokenData(BaseModel):
    """Data structure for JWT token payload."""
    sub: str  # Subject (user ID)
    type: TokenType
    exp: datetime
    iat: datetime
    jti: Optional[str] = None  # JWT ID for token revocation
    scopes: list[str] = Field(default_factory=list)  # For permission scopes
    
    # Additional claims for extensibility
    email: Optional[str] = None
    is_superuser: bool = False
    
    # OAuth/Social auth metadata (future use)
    provider: Optional[str] = None  # "google", "github", etc.
    provider_user_id: Optional[str] = None


def create_access_token(
    subject: str,
    expires_delta: Optional[timedelta] = None,
    scopes: Optional[list[str]] = None,
    additional_claims: Optional[dict[str, Any]] = None,
) -> str:
    """
    Create a JWT access token.
    
    Args:
        subject: User identifier (typically user ID)
        expires_delta: Optional custom expiration time
        scopes: Optional list of permission scopes
        additional_claims: Optional additional JWT claims
        
    Returns:
        Encoded JWT token string
        
    Example:
        >>> token = create_access_token(subject="user123")
        >>> # Token valid for 30 minutes (default)
    """
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(
            minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES
        )
    
    to_encode = {
        "sub": subject,
        "type": TokenType.ACCESS.value,
        "exp": expire,
        "iat": datetime.now(timezone.utc),
        "scopes": scopes or [],
    }
    
    # Add additional claims if provided
    if additional_claims:
        to_encode.update(additional_claims)
    
    encoded_jwt = jwt.encode(
        to_encode,
        settings.SECRET_KEY,
        algorithm=settings.ALGORITHM
    )
    return encoded_jwt


def create_refresh_token(
    subject: str,
    expires_delta: Optional[timedelta] = None,
) -> str:
    """
    Create a JWT refresh token.
    
    Args:
        subject: User identifier (typically user ID)
        expires_delta: Optional custom expiration time
        
    Returns:
        Encoded JWT refresh token string
        
    Example:
        >>> refresh_token = create_refresh_token(subject="user123")
        >>> # Token valid for 7 days (default)
    """
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(
            days=settings.REFRESH_TOKEN_EXPIRE_DAYS
        )
    
    to_encode = {
        "sub": subject,
        "type": TokenType.REFRESH.value,
        "exp": expire,
        "iat": datetime.now(timezone.utc),
    }
    
    encoded_jwt = jwt.encode(
        to_encode,
        settings.SECRET_KEY,
        algorithm=settings.ALGORITHM
    )
    return encoded_jwt


def decode_token(token: str, token_type: Optional[TokenType] = None) -> TokenData:
    """
    Decode and validate a JWT token.
    
    Args:
        token: JWT token string to decode
        token_type: Expected token type (for validation)
        
    Returns:
        TokenData object with decoded claims
        
    Raises:
        JWTError: If token is invalid or expired
        ValueError: If token type doesn't match expected type
        
    Example:
        >>> token = create_access_token(subject="user123")
        >>> data = decode_token(token, TokenType.ACCESS)
        >>> data.sub
        'user123'
    """
    try:
        payload = jwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=[settings.ALGORITHM]
        )
        
        # Validate token type if specified
        if token_type and payload.get("type") != token_type.value:
            raise ValueError(f"Invalid token type. Expected {token_type.value}")
        
        # Convert exp and iat to datetime objects
        exp = datetime.fromtimestamp(payload["exp"], tz=timezone.utc)
        iat = datetime.fromtimestamp(payload["iat"], tz=timezone.utc)
        
        token_data = TokenData(
            sub=payload["sub"],
            type=TokenType(payload["type"]),
            exp=exp,
            iat=iat,
            jti=payload.get("jti"),
            scopes=payload.get("scopes", []),
            email=payload.get("email"),
            is_superuser=payload.get("is_superuser", False),
            provider=payload.get("provider"),
            provider_user_id=payload.get("provider_user_id"),
        )
        
        return token_data
        
    except JWTError as e:
        raise JWTError(f"Could not validate credentials: {str(e)}")


def verify_token(token: str, token_type: TokenType = TokenType.ACCESS) -> Optional[str]:
    """
    Verify a token and return the subject (user ID).
    
    Args:
        token: JWT token to verify
        token_type: Expected token type
        
    Returns:
        User ID (subject) if valid, None otherwise
        
    Example:
        >>> token = create_access_token(subject="user123")
        >>> user_id = verify_token(token)
        >>> user_id
        'user123'
    """
    try:
        token_data = decode_token(token, token_type)
        return token_data.sub
    except (JWTError, ValueError):
        return None


# ============================================================================
# Token Pair Management
# ============================================================================

class TokenPair(BaseModel):
    """Access and refresh token pair."""
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int = settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60  # seconds


def create_token_pair(
    subject: str,
    scopes: Optional[list[str]] = None,
    additional_claims: Optional[dict[str, Any]] = None,
) -> TokenPair:
    """
    Create both access and refresh tokens.
    
    Args:
        subject: User identifier
        scopes: Optional permission scopes
        additional_claims: Optional additional claims
        
    Returns:
        TokenPair with both tokens
        
    Example:
        >>> tokens = create_token_pair(subject="user123", scopes=["read", "write"])
        >>> tokens.access_token
        'eyJ...'
        >>> tokens.refresh_token
        'eyJ...'
    """
    access_token = create_access_token(
        subject=subject,
        scopes=scopes,
        additional_claims=additional_claims,
    )
    refresh_token = create_refresh_token(subject=subject)
    
    return TokenPair(
        access_token=access_token,
        refresh_token=refresh_token,
    )


# ============================================================================
# Future Authentication Methods (Extensibility)
# ============================================================================

class AuthProvider(str, Enum):
    """Supported authentication providers."""
    LOCAL = "local"  # Email/password
    GOOGLE = "google"
    GITHUB = "github"
    MICROSOFT = "microsoft"
    # Add more as needed


class AuthMethod(BaseModel):
    """Authentication method metadata."""
    provider: AuthProvider
    provider_user_id: Optional[str] = None
    email: Optional[str] = None
    is_verified: bool = False
    metadata: dict[str, Any] = Field(default_factory=dict)


# Placeholder for future OAuth implementation
def create_oauth_token(
    provider: AuthProvider,
    provider_user_id: str,
    user_id: str,
    email: str,
) -> str:
    """
    Create a token for OAuth-authenticated users.
    
    This is a placeholder for future OAuth implementation.
    
    Args:
        provider: OAuth provider (google, github, etc.)
        provider_user_id: User ID from the OAuth provider
        user_id: Internal user ID
        email: User email
        
    Returns:
        JWT access token with OAuth metadata
    """
    additional_claims = {
        "provider": provider.value,
        "provider_user_id": provider_user_id,
        "email": email,
    }
    
    return create_access_token(
        subject=user_id,
        additional_claims=additional_claims,
    )


# ============================================================================
# Security Utilities
# ============================================================================

def generate_secure_token(length: int = 32) -> str:
    """
    Generate a cryptographically secure random token.
    
    Useful for:
    - Email verification tokens
    - Password reset tokens
    - API keys
    - Session IDs
    
    Args:
        length: Length of the token
        
    Returns:
        URL-safe random token string
        
    Example:
        >>> token = generate_secure_token()
        >>> len(token) >= 32
        True
    """
    import secrets
    return secrets.token_urlsafe(length)


def constant_time_compare(val1: str, val2: str) -> bool:
    """
    Compare two strings in constant time to prevent timing attacks.
    
    Args:
        val1: First string
        val2: Second string
        
    Returns:
        True if strings are equal, False otherwise
    """
    import hmac
    return hmac.compare_digest(val1, val2)
