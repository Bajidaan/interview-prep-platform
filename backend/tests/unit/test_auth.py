"""Unit tests for authentication."""

import pytest
from app.core.security import get_password_hash, verify_password, create_access_token


class TestPasswordHashing:
    """Test password hashing utilities."""

    def test_password_hash_and_verify(self):
        """Test that passwords are properly hashed and verified."""
        password = "testpassword123"
        hashed = get_password_hash(password)

        assert hashed != password
        assert verify_password(password, hashed)
        assert not verify_password("wrongpassword", hashed)

    def test_different_passwords_different_hashes(self):
        """Test that different passwords produce different hashes."""
        hash1 = get_password_hash("password1")
        hash2 = get_password_hash("password2")

        assert hash1 != hash2


class TestJWTTokens:
    """Test JWT token generation."""

    def test_create_access_token(self):
        """Test access token creation."""
        token = create_access_token("user123")
        assert token is not None
        assert len(token) > 0
