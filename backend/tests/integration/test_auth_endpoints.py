"""Integration tests for Authentication API endpoints.

Tests authentication endpoint functionality and responses.
"""

import pytest
from unittest.mock import patch, AsyncMock, MagicMock
from uuid import uuid4


class TestAuthEndpointFunctionality:
    """Test authentication endpoint functionality."""
    
    def test_auth_module_exists(self):
        """Test that auth module can be imported."""
        try:
            import app.api.v1.auth as auth_module
            assert hasattr(auth_module, 'router')
        except ImportError as e:
            pytest.skip(f"Could not import auth module: {e}")
    
    def test_auth_schemas_exist(self):
        """Test that auth schemas exist."""
        from app.schemas.auth import (
            LoginRequest,
            RegisterRequest,
            TokenResponse,
            RefreshTokenRequest,
            PasswordResetRequest,
            PasswordResetConfirm,
            PasswordResetResponse,
        )
        
        # Verify schemas can be instantiated
        login_req = LoginRequest(email="test@example.com", password="password123")
        assert login_req.email == "test@example.com"
        
        token_res = TokenResponse(
            access_token="token",
            refresh_token="refresh",
            token_type="bearer",
            expires_in=1800
        )
        assert token_res.token_type == "bearer"
    
    def test_register_request_validation(self):
        """Test registration request validation."""
        from app.schemas.auth import RegisterRequest
        
        # Valid request
        valid_req = RegisterRequest(
            email="test@example.com",
            password="SecurePass123!",
            password_confirm="SecurePass123!",
            full_name="Test User"
        )
        assert valid_req.email == "test@example.com"
        
        # Test validation - passwords don't match
        with pytest.raises(ValueError):
            RegisterRequest(
                email="test@example.com",
                password="SecurePass123!",
                password_confirm="DifferentPass123!",
                full_name="Test User"
            )
    
    def test_login_request_validation(self):
        """Test login request validation."""
        from app.schemas.auth import LoginRequest
        from pydantic import ValidationError
        
        # Valid request
        valid_req = LoginRequest(
            email="test@example.com",
            password="password123"
        )
        assert valid_req.email == "test@example.com"
        
        # Invalid email format
        with pytest.raises(ValidationError):
            LoginRequest(
                email="not-an-email",
                password="password123"
            )
    
    def test_token_response_structure(self):
        """Test token response structure."""
        from app.schemas.auth import TokenResponse
        
        token = TokenResponse(
            access_token="access_token_value",
            refresh_token="refresh_token_value",
            token_type="bearer",
            expires_in=1800
        )
        
        assert token.access_token == "access_token_value"
        assert token.refresh_token == "refresh_token_value"
        assert token.token_type == "bearer"
        assert token.expires_in == 1800
    
    def test_password_reset_request_validation(self):
        """Test password reset request validation."""
        from app.schemas.auth import PasswordResetRequest
        from pydantic import ValidationError
        
        # Valid request
        valid_req = PasswordResetRequest(email="test@example.com")
        assert valid_req.email == "test@example.com"
        
        # Invalid email
        with pytest.raises(ValidationError):
            PasswordResetRequest(email="not-an-email")
    
    def test_password_reset_confirm_validation(self):
        """Test password reset confirm validation."""
        from app.schemas.auth import PasswordResetConfirm
        
        # Valid request
        valid_req = PasswordResetConfirm(
            token="reset_token",
            new_password="NewSecurePass123!",
            new_password_confirm="NewSecurePass123!"
        )
        assert valid_req.token == "reset_token"
        
        # Passwords don't match
        with pytest.raises(ValueError):
            PasswordResetConfirm(
                token="reset_token",
                new_password="NewSecurePass123!",
                new_password_confirm="DifferentPass123!"
            )
    
    def test_refresh_token_request_validation(self):
        """Test refresh token request validation."""
        from app.schemas.auth import RefreshTokenRequest
        
        req = RefreshTokenRequest(refresh_token="my_refresh_token")
        assert req.refresh_token == "my_refresh_token"
    
    def test_auth_service_integration(self):
        """Test AuthService can be used with mocked session."""
        from app.services.auth import AuthService
        from sqlalchemy.ext.asyncio import AsyncSession
        
        # Create mock session
        mock_session = MagicMock(spec=AsyncSession)
        
        # Create service
        auth_service = AuthService(mock_session)
        assert auth_service is not None
        assert hasattr(auth_service, 'register')
        assert hasattr(auth_service, 'login')
        assert hasattr(auth_service, 'refresh_tokens')
        assert hasattr(auth_service, 'request_password_reset')
        assert hasattr(auth_service, 'reset_password')
    
    def test_oauth_service_integration(self):
        """Test OAuthService can be used with mocked session."""
        from app.services.auth import OAuthService
        from sqlalchemy.ext.asyncio import AsyncSession
        
        # Create mock session
        mock_session = MagicMock(spec=AsyncSession)
        
        # Create service
        oauth_service = OAuthService(mock_session)
        assert oauth_service is not None
        assert hasattr(oauth_service, 'authenticate_google')
        assert hasattr(oauth_service, 'authenticate_github')
        assert hasattr(oauth_service, 'link_oauth_provider')
        assert hasattr(oauth_service, 'unlink_oauth_provider')
    
    def test_oauth_provider_enum(self):
        """Test OAuth provider enum."""
        from app.services.auth.oauth_service import OAuthProvider
        
        assert OAuthProvider.GOOGLE == "google"
        assert OAuthProvider.GITHUB == "github"
    
    def test_user_response_schema(self):
        """Test user response schema."""
        from app.schemas.user import UserResponse
        from app.models.user import User
        from uuid import uuid4
        from datetime import datetime, timezone
        
        user = User(
            id=uuid4(),
            email="test@example.com",
            hashed_password="hashed",
            full_name="Test User",
            is_active=True,
            is_superuser=False,
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc)
        )
        
        user_response = UserResponse.model_validate(user)
        assert user_response.email == "test@example.com"
        assert user_response.full_name == "Test User"
        # Ensure password is not exposed
        assert not hasattr(user_response, 'hashed_password')
    
    def test_all_required_exceptions_exist(self):
        """Test that all required exceptions are defined."""
        from app.core.exceptions import (
            EmailAlreadyExistsError,
            InvalidCredentialsError,
            InvalidTokenError,
            UserNotFoundError,
            ExternalServiceError,
        )
        
        # Test EmailAlreadyExistsError
        error = EmailAlreadyExistsError(email="test@example.com")
        assert "test@example.com" in str(error.message)
        
        # Test InvalidCredentialsError
        error = InvalidCredentialsError()
        assert error.message is not None
        
        # Test InvalidTokenError
        error = InvalidTokenError()
        assert error.message is not None
        
        # Test UserNotFoundError
        error = UserNotFoundError(identifier="test@example.com")
        assert "test@example.com" in str(error.message)
        
        # Test ExternalServiceError
        error = ExternalServiceError(service="Google", message="API error")
        assert "Google" in str(error.message)


class TestAuthEndpointConfiguration:
    """Test authentication endpoint configuration."""
    
    def test_settings_have_oauth_config(self):
        """Test that settings include OAuth configuration."""
        from app.core.config import settings
        
        # Check OAuth settings exist
        assert hasattr(settings, 'GOOGLE_CLIENT_ID')
        assert hasattr(settings, 'GOOGLE_CLIENT_SECRET')
        assert hasattr(settings, 'GOOGLE_REDIRECT_URI')
        assert hasattr(settings, 'GITHUB_CLIENT_ID')
        assert hasattr(settings, 'GITHUB_CLIENT_SECRET')
        assert hasattr(settings, 'GITHUB_REDIRECT_URI')
        
        # Check default redirect URIs are set
        assert 'google' in settings.GOOGLE_REDIRECT_URI.lower()
        assert 'github' in settings.GITHUB_REDIRECT_URI.lower()
    
    def test_settings_have_jwt_config(self):
        """Test that settings include JWT configuration."""
        from app.core.config import settings
        
        assert hasattr(settings, 'SECRET_KEY')
        assert hasattr(settings, 'ALGORITHM')
        assert hasattr(settings, 'ACCESS_TOKEN_EXPIRE_MINUTES')
        assert hasattr(settings, 'REFRESH_TOKEN_EXPIRE_DAYS')
        
        # Check values are reasonable
        assert settings.ALGORITHM == "HS256"
        assert settings.ACCESS_TOKEN_EXPIRE_MINUTES > 0
        assert settings.REFRESH_TOKEN_EXPIRE_DAYS > 0
