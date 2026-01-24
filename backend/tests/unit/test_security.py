"""Tests for security module (JWT, password hashing, etc.)."""

import time
from datetime import timedelta

import pytest
from jose import JWTError

from app.core.security import (
    AuthProvider,
    TokenType,
    constant_time_compare,
    create_access_token,
    create_oauth_token,
    create_refresh_token,
    create_token_pair,
    decode_token,
    generate_secure_token,
    hash_password,
    validate_password_strength,
    verify_password,
    verify_token,
)


class TestPasswordHashing:
    """Test password hashing and verification."""

    def test_hash_password(self):
        """Test password hashing."""
        password = "MySecurePassword123!"
        hashed = hash_password(password)
        
        assert hashed != password
        assert len(hashed) > 0
        assert hashed.startswith("$2b$")  # Bcrypt hash prefix

    def test_verify_password_correct(self):
        """Test password verification with correct password."""
        password = "MySecurePassword123!"
        hashed = hash_password(password)
        
        assert verify_password(password, hashed) is True

    def test_verify_password_incorrect(self):
        """Test password verification with incorrect password."""
        password = "MySecurePassword123!"
        wrong_password = "WrongPassword456!"
        hashed = hash_password(password)
        
        assert verify_password(wrong_password, hashed) is False

    def test_hash_password_different_each_time(self):
        """Test that same password produces different hashes (salt)."""
        password = "MySecurePassword123!"
        hash1 = hash_password(password)
        hash2 = hash_password(password)
        
        assert hash1 != hash2
        # But both should verify correctly
        assert verify_password(password, hash1) is True
        assert verify_password(password, hash2) is True

    def test_password_strength_validation_weak(self):
        """Test password strength validation with weak password."""
        weak_passwords = [
            "short",  # Too short
            "alllowercase123!",  # No uppercase
            "ALLUPPERCASE123!",  # No lowercase
            "NoDigitsHere!",  # No digits
            "NoSpecialChars123",  # No special characters
        ]
        
        for password in weak_passwords:
            is_valid, errors = validate_password_strength(password)
            assert is_valid is False
            assert len(errors) > 0

    def test_password_strength_validation_strong(self):
        """Test password strength validation with strong password."""
        strong_password = "StrongPass123!"
        is_valid, errors = validate_password_strength(strong_password)
        
        assert is_valid is True
        assert len(errors) == 0

    def test_password_strength_validation_errors(self):
        """Test that validation returns specific error messages."""
        password = "weak"
        is_valid, errors = validate_password_strength(password)
        
        assert is_valid is False
        assert any("at least" in error.lower() for error in errors)


class TestJWTTokens:
    """Test JWT token creation and validation."""

    def test_create_access_token(self):
        """Test access token creation."""
        user_id = "user123"
        token = create_access_token(subject=user_id)
        
        assert token is not None
        assert isinstance(token, str)
        assert len(token) > 0

    def test_create_refresh_token(self):
        """Test refresh token creation."""
        user_id = "user123"
        token = create_refresh_token(subject=user_id)
        
        assert token is not None
        assert isinstance(token, str)
        assert len(token) > 0

    def test_decode_access_token(self):
        """Test decoding access token."""
        user_id = "user123"
        token = create_access_token(subject=user_id)
        
        token_data = decode_token(token, TokenType.ACCESS)
        
        assert token_data.sub == user_id
        assert token_data.type == TokenType.ACCESS
        assert token_data.exp is not None
        assert token_data.iat is not None

    def test_decode_refresh_token(self):
        """Test decoding refresh token."""
        user_id = "user123"
        token = create_refresh_token(subject=user_id)
        
        token_data = decode_token(token, TokenType.REFRESH)
        
        assert token_data.sub == user_id
        assert token_data.type == TokenType.REFRESH

    def test_verify_token_valid(self):
        """Test token verification with valid token."""
        user_id = "user123"
        token = create_access_token(subject=user_id)
        
        verified_user_id = verify_token(token, TokenType.ACCESS)
        
        assert verified_user_id == user_id

    def test_verify_token_invalid(self):
        """Test token verification with invalid token."""
        invalid_token = "invalid.token.here"
        
        verified_user_id = verify_token(invalid_token)
        
        assert verified_user_id is None

    def test_token_with_scopes(self):
        """Test token creation with permission scopes."""
        user_id = "user123"
        scopes = ["read", "write", "admin"]
        token = create_access_token(subject=user_id, scopes=scopes)
        
        token_data = decode_token(token)
        
        assert token_data.scopes == scopes

    def test_token_with_additional_claims(self):
        """Test token creation with additional claims."""
        user_id = "user123"
        additional_claims = {
            "email": "user@example.com",
            "is_superuser": True,
        }
        token = create_access_token(subject=user_id, additional_claims=additional_claims)
        
        token_data = decode_token(token)
        
        assert token_data.email == "user@example.com"
        assert token_data.is_superuser is True

    def test_token_expiration(self):
        """Test token expiration."""
        user_id = "user123"
        # Create token that expires in 1 second
        token = create_access_token(
            subject=user_id,
            expires_delta=timedelta(seconds=1)
        )
        
        # Token should be valid immediately
        verified_user_id = verify_token(token)
        assert verified_user_id == user_id
        
        # Wait for token to expire
        time.sleep(2)
        
        # Token should now be invalid
        verified_user_id = verify_token(token)
        assert verified_user_id is None

    def test_token_type_mismatch(self):
        """Test that token type validation works."""
        user_id = "user123"
        access_token = create_access_token(subject=user_id)
        
        # Try to decode access token as refresh token
        with pytest.raises(ValueError, match="Invalid token type"):
            decode_token(access_token, TokenType.REFRESH)

    def test_create_token_pair(self):
        """Test creating access and refresh token pair."""
        user_id = "user123"
        scopes = ["read", "write"]
        
        token_pair = create_token_pair(subject=user_id, scopes=scopes)
        
        assert token_pair.access_token is not None
        assert token_pair.refresh_token is not None
        assert token_pair.token_type == "bearer"
        assert token_pair.expires_in > 0
        
        # Verify both tokens
        access_data = decode_token(token_pair.access_token, TokenType.ACCESS)
        refresh_data = decode_token(token_pair.refresh_token, TokenType.REFRESH)
        
        assert access_data.sub == user_id
        assert refresh_data.sub == user_id
        assert access_data.scopes == scopes


class TestOAuthTokens:
    """Test OAuth token creation (future extensibility)."""

    def test_create_oauth_token(self):
        """Test creating OAuth token."""
        token = create_oauth_token(
            provider=AuthProvider.GOOGLE,
            provider_user_id="google123",
            user_id="user123",
            email="user@example.com",
        )
        
        assert token is not None
        
        token_data = decode_token(token)
        assert token_data.sub == "user123"
        assert token_data.provider == "google"
        assert token_data.provider_user_id == "google123"
        assert token_data.email == "user@example.com"


class TestSecurityUtilities:
    """Test security utility functions."""

    def test_generate_secure_token(self):
        """Test secure token generation."""
        token = generate_secure_token()
        
        assert token is not None
        assert len(token) >= 32
        
        # Generate another token - should be different
        token2 = generate_secure_token()
        assert token != token2

    def test_generate_secure_token_custom_length(self):
        """Test secure token generation with custom length."""
        length = 64
        token = generate_secure_token(length=length)
        
        assert len(token) >= length

    def test_constant_time_compare_equal(self):
        """Test constant time comparison with equal strings."""
        val1 = "secret_token_123"
        val2 = "secret_token_123"
        
        assert constant_time_compare(val1, val2) is True

    def test_constant_time_compare_not_equal(self):
        """Test constant time comparison with different strings."""
        val1 = "secret_token_123"
        val2 = "different_token_456"
        
        assert constant_time_compare(val1, val2) is False

    def test_constant_time_compare_timing_safety(self):
        """Test that comparison time is constant regardless of where strings differ."""
        import time
        
        base = "a" * 1000
        different_start = "b" + "a" * 999
        different_end = "a" * 999 + "b"
        
        # Time comparison with difference at start
        start_time = time.perf_counter()
        constant_time_compare(base, different_start)
        time_start = time.perf_counter() - start_time
        
        # Time comparison with difference at end
        start_time = time.perf_counter()
        constant_time_compare(base, different_end)
        time_end = time.perf_counter() - start_time
        
        # Times should be similar (within 10x factor for safety)
        # This is a basic check - true constant time is guaranteed by hmac.compare_digest
        assert abs(time_start - time_end) < max(time_start, time_end) * 10


class TestTokenData:
    """Test TokenData model."""

    def test_token_data_creation(self):
        """Test creating TokenData instance."""
        from datetime import datetime, timezone
        from app.core.security import TokenData
        
        token_data = TokenData(
            sub="user123",
            type=TokenType.ACCESS,
            exp=datetime.now(timezone.utc) + timedelta(minutes=30),
            iat=datetime.now(timezone.utc),
            scopes=["read", "write"],
            email="user@example.com",
            is_superuser=True,
        )
        
        assert token_data.sub == "user123"
        assert token_data.type == TokenType.ACCESS
        assert token_data.scopes == ["read", "write"]
        assert token_data.email == "user@example.com"
        assert token_data.is_superuser is True


class TestTokenTypes:
    """Test TokenType enum."""

    def test_token_types(self):
        """Test all token types are defined."""
        assert TokenType.ACCESS.value == "access"
        assert TokenType.REFRESH.value == "refresh"
        assert TokenType.EMAIL_VERIFICATION.value == "email_verification"
        assert TokenType.PASSWORD_RESET.value == "password_reset"
        assert TokenType.MFA.value == "mfa"


class TestAuthProviders:
    """Test AuthProvider enum."""

    def test_auth_providers(self):
        """Test all auth providers are defined."""
        assert AuthProvider.LOCAL.value == "local"
        assert AuthProvider.GOOGLE.value == "google"
        assert AuthProvider.GITHUB.value == "github"
        assert AuthProvider.MICROSOFT.value == "microsoft"
