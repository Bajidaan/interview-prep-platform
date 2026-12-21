"""Unit tests for AuthService.

Tests authentication operations including:
- User registration
- Login with password verification
- Token generation and refresh
- Password reset flow
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4
from datetime import datetime, timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.services.auth.auth_service import AuthService
from app.schemas.auth import (
    LoginRequest,
    RegisterRequest,
    PasswordResetRequest,
    PasswordResetConfirm,
    RefreshTokenRequest,
)
from app.core.exceptions import (
    EmailAlreadyExistsError,
    InvalidCredentialsError,
    InvalidTokenError,
    UserNotFoundError,
)


class TestAuthService:
    """Test suite for AuthService."""
    
    @pytest.fixture
    def mock_session(self):
        """Create a mock async session."""
        session = AsyncMock(spec=AsyncSession)
        return session
    
    @pytest.fixture
    def auth_service(self, mock_session):
        """Create AuthService instance with mock session."""
        return AuthService(mock_session)
    
    @pytest.fixture
    def sample_user(self):
        """Create a sample user instance."""
        return User(
            id=uuid4(),
            email="test@example.com",
            hashed_password="$2b$12$hashedpassword",
            full_name="Test User",
            is_active=True,
            is_superuser=False
        )
    
    @pytest.fixture
    def register_data(self):
        """Create sample registration data."""
        return RegisterRequest(
            email="newuser@example.com",
            password="SecurePass123!",
            password_confirm="SecurePass123!",
            full_name="New User"
        )
    
    @pytest.fixture
    def login_data(self):
        """Create sample login data."""
        return LoginRequest(
            email="test@example.com",
            password="SecurePass123!"
        )
    
    # =================================================================
    # Registration Tests
    # =================================================================
    
    @pytest.mark.asyncio
    async def test_register_success(self, auth_service, register_data, mock_session):
        """Test successful user registration."""
        # Arrange
        created_user = User(
            id=uuid4(),
            email=register_data.email,
            hashed_password="$2b$12$hashedpassword",
            full_name=register_data.full_name,
            is_active=True,
            is_superuser=False
        )
        
        with patch.object(auth_service.user_repo, 'email_exists', return_value=False):
            with patch.object(auth_service.user_repo, 'create_user', return_value=created_user):
                # Act
                user, tokens = await auth_service.register(register_data)
                
                # Assert
                assert user.email == register_data.email
                assert user.full_name == register_data.full_name
                assert tokens.access_token is not None
                assert tokens.refresh_token is not None
                assert tokens.token_type == "bearer"
    
    @pytest.mark.asyncio
    async def test_register_duplicate_email(self, auth_service, register_data):
        """Test registration with existing email raises error."""
        # Arrange
        with patch.object(auth_service.user_repo, 'email_exists', return_value=True):
            # Act & Assert
            with pytest.raises(EmailAlreadyExistsError):
                await auth_service.register(register_data)
    
    # =================================================================
    # Login Tests
    # =================================================================
    
    @pytest.mark.asyncio
    @patch('app.services.auth.auth_service.verify_password')
    async def test_login_success(self, mock_verify, auth_service, login_data, sample_user):
        """Test successful login."""
        # Arrange
        mock_verify.return_value = True
        
        with patch.object(auth_service.user_repo, 'get_by_email', return_value=sample_user):
            # Act
            user, tokens = await auth_service.login(login_data)
            
            # Assert
            assert user.email == login_data.email
            assert tokens.access_token is not None
            assert tokens.refresh_token is not None
            mock_verify.assert_called_once_with(login_data.password, sample_user.hashed_password)
    
    @pytest.mark.asyncio
    async def test_login_user_not_found(self, auth_service, login_data):
        """Test login with non-existent user raises error."""
        # Arrange
        with patch.object(auth_service.user_repo, 'get_by_email', return_value=None):
            # Act & Assert
            with pytest.raises(InvalidCredentialsError):
                await auth_service.login(login_data)
    
    @pytest.mark.asyncio
    @patch('app.services.auth.auth_service.verify_password')
    async def test_login_wrong_password(self, mock_verify, auth_service, login_data, sample_user):
        """Test login with wrong password raises error."""
        # Arrange
        mock_verify.return_value = False
        
        with patch.object(auth_service.user_repo, 'get_by_email', return_value=sample_user):
            # Act & Assert
            with pytest.raises(InvalidCredentialsError):
                await auth_service.login(login_data)
    
    @pytest.mark.asyncio
    async def test_login_inactive_user(self, auth_service, login_data, sample_user):
        """Test login with inactive user raises error."""
        # Arrange
        sample_user.is_active = False
        
        with patch.object(auth_service.user_repo, 'get_by_email', return_value=sample_user):
            # Act & Assert
            with pytest.raises(InvalidCredentialsError):
                await auth_service.login(login_data)
    
    # =================================================================
    # Token Refresh Tests
    # =================================================================
    
    @pytest.mark.asyncio
    @patch('app.services.auth.auth_service.decode_token')
    async def test_refresh_tokens_success(self, mock_decode, auth_service, sample_user):
        """Test successful token refresh."""
        # Arrange - create a mock TokenData object
        from app.core.security import TokenType, TokenData
        from datetime import datetime, timezone
        
        mock_token_data = TokenData(
            sub=str(sample_user.id),
            type=TokenType.REFRESH,
            exp=datetime.now(timezone.utc) + timedelta(days=7),
            iat=datetime.now(timezone.utc)
        )
        mock_decode.return_value = mock_token_data
        
        with patch.object(auth_service.user_repo, 'get', return_value=sample_user):
            # Act
            tokens = await auth_service.refresh_tokens("valid_refresh_token")
            
            # Assert
            assert tokens.access_token is not None
            assert tokens.refresh_token is not None
            mock_decode.assert_called_once_with("valid_refresh_token")
    
    @pytest.mark.asyncio
    @patch('app.services.auth.auth_service.decode_token')
    async def test_refresh_tokens_invalid_token(self, mock_decode, auth_service):
        """Test token refresh with invalid token raises error."""
        # Arrange
        mock_decode.side_effect = Exception("Invalid token")
        
        # Act & Assert
        with pytest.raises(InvalidTokenError):
            await auth_service.refresh_tokens("invalid_token")
    
    @pytest.mark.asyncio
    @patch('app.services.auth.auth_service.decode_token')
    async def test_refresh_tokens_wrong_type(self, mock_decode, auth_service):
        """Test token refresh with access token instead of refresh token."""
        # Arrange - create a mock TokenData object with wrong type
        from app.core.security import TokenType, TokenData
        from datetime import datetime, timezone
        
        mock_token_data = TokenData(
            sub=str(uuid4()),
            type=TokenType.ACCESS,  # Wrong type
            exp=datetime.now(timezone.utc) + timedelta(minutes=30),
            iat=datetime.now(timezone.utc)
        )
        mock_decode.return_value = mock_token_data
        
        # Act & Assert
        with pytest.raises(InvalidTokenError, match="Not a refresh token"):
            await auth_service.refresh_tokens("access_token")
    
    @pytest.mark.asyncio
    @patch('app.services.auth.auth_service.decode_token')
    async def test_refresh_tokens_user_not_found(self, mock_decode, auth_service):
        """Test token refresh when user no longer exists."""
        # Arrange
        from app.core.security import TokenType, TokenData
        from datetime import datetime, timezone
        
        user_id = uuid4()
        mock_token_data = TokenData(
            sub=str(user_id),
            type=TokenType.REFRESH,
            exp=datetime.now(timezone.utc) + timedelta(days=7),
            iat=datetime.now(timezone.utc)
        )
        mock_decode.return_value = mock_token_data
        
        with patch.object(auth_service.user_repo, 'get', return_value=None):
            # Act & Assert
            with pytest.raises(UserNotFoundError):
                await auth_service.refresh_tokens("valid_refresh_token")
    
    @pytest.mark.asyncio
    @patch('app.services.auth.auth_service.decode_token')
    async def test_refresh_tokens_inactive_user(self, mock_decode, auth_service, sample_user):
        """Test token refresh with inactive user raises error."""
        # Arrange
        from app.core.security import TokenType, TokenData
        from datetime import datetime, timezone
        
        sample_user.is_active = False
        mock_token_data = TokenData(
            sub=str(sample_user.id),
            type=TokenType.REFRESH,
            exp=datetime.now(timezone.utc) + timedelta(days=7),
            iat=datetime.now(timezone.utc)
        )
        mock_decode.return_value = mock_token_data
        
        with patch.object(auth_service.user_repo, 'get', return_value=sample_user):
            # Act & Assert
            with pytest.raises(InvalidCredentialsError):
                await auth_service.refresh_tokens("valid_refresh_token")
    
    # =================================================================
    # Password Reset Tests
    # =================================================================
    
    @pytest.mark.asyncio
    @patch('app.services.auth.auth_service.create_access_token')
    async def test_request_password_reset_success(self, mock_create_token, auth_service, sample_user):
        """Test successful password reset request."""
        # Arrange
        mock_create_token.return_value = "reset_token_123"
        reset_data = PasswordResetRequest(email=sample_user.email)
        
        with patch.object(auth_service.user_repo, 'get_by_email', return_value=sample_user):
            # Act
            reset_token = await auth_service.request_password_reset(reset_data)
            
            # Assert
            assert reset_token == "reset_token_123"
            mock_create_token.assert_called_once()
            # Verify token includes user info
            call_kwargs = mock_create_token.call_args[1]
            assert call_kwargs['subject'] == str(sample_user.id)
            assert call_kwargs['additional_claims']['email'] == sample_user.email
    
    @pytest.mark.asyncio
    async def test_request_password_reset_user_not_found(self, auth_service):
        """Test password reset request for non-existent user."""
        # Arrange
        reset_data = PasswordResetRequest(email="nonexistent@example.com")
        
        with patch.object(auth_service.user_repo, 'get_by_email', return_value=None):
            # Act & Assert
            with pytest.raises(UserNotFoundError):
                await auth_service.request_password_reset(reset_data)
    
    @pytest.mark.asyncio
    @patch('app.services.auth.auth_service.decode_token')
    async def test_reset_password_success(self, mock_decode, auth_service, sample_user):
        """Test successful password reset."""
        # Arrange
        from app.core.security import TokenType, TokenData
        from datetime import datetime, timezone
        
        mock_token_data = TokenData(
            sub=str(sample_user.id),
            type=TokenType.ACCESS,  # Password reset uses access tokens
            exp=datetime.now(timezone.utc) + timedelta(hours=1),
            iat=datetime.now(timezone.utc)
        )
        mock_decode.return_value = mock_token_data
        
        reset_data = PasswordResetConfirm(
            token="reset_token_123",
            new_password="NewSecurePass123!",
            new_password_confirm="NewSecurePass123!"
        )
        
        # Mock user_repo.get and update_password
        with patch.object(auth_service.user_repo, 'get', return_value=sample_user):
            with patch.object(auth_service.user_repo, 'update_password') as mock_update:
                # Configure update to return the same user
                async def update_side_effect(*args, **kwargs):
                    return sample_user
                
                mock_update.side_effect = update_side_effect
                
                # Act
                user = await auth_service.reset_password(reset_data)
                
                # Assert
                assert user is not None
                mock_decode.assert_called_once_with(reset_data.token)
                mock_update.assert_called_once()
    
    @pytest.mark.asyncio
    @patch('app.services.auth.auth_service.decode_token')
    async def test_reset_password_invalid_token(self, mock_decode, auth_service):
        """Test password reset with invalid token."""
        # Arrange
        mock_decode.side_effect = Exception("Invalid token")
        
        reset_data = PasswordResetConfirm(
            token="invalid_token",
            new_password="NewSecurePass123!",
            new_password_confirm="NewSecurePass123!"
        )
        
        # Act & Assert
        with pytest.raises(InvalidTokenError):
            await auth_service.reset_password(reset_data)
    
    @pytest.mark.asyncio
    @patch('app.services.auth.auth_service.decode_token')
    async def test_reset_password_wrong_token_type(self, mock_decode, auth_service):
        """Test password reset with wrong token type."""
        # Arrange - password reset tokens are access tokens, so this test is less relevant
        # But we can test with a refresh token
        from app.core.security import TokenType, TokenData
        from datetime import datetime, timezone
        
        mock_token_data = TokenData(
            sub=str(uuid4()),
            type=TokenType.REFRESH,  # Wrong type for password reset
            exp=datetime.now(timezone.utc) + timedelta(hours=1),
            iat=datetime.now(timezone.utc)
        )
        mock_decode.return_value = mock_token_data
        
        reset_data = PasswordResetConfirm(
            token="refresh_token",
            new_password="NewSecurePass123!",
            new_password_confirm="NewSecurePass123!"
        )
        
        # Act & Assert
        with pytest.raises(InvalidTokenError, match="Not a password reset token"):
            await auth_service.reset_password(reset_data)
    
    # =================================================================
    # Get Current User Tests
    # =================================================================
    
    @pytest.mark.asyncio
    @patch('app.services.auth.auth_service.decode_token')
    async def test_get_current_user_success(self, mock_decode, auth_service, sample_user):
        """Test getting current user from valid token."""
        # Arrange
        from app.core.security import TokenType, TokenData
        from datetime import datetime, timezone
        
        mock_token_data = TokenData(
            sub=str(sample_user.id),
            type=TokenType.ACCESS,
            exp=datetime.now(timezone.utc) + timedelta(minutes=30),
            iat=datetime.now(timezone.utc)
        )
        mock_decode.return_value = mock_token_data
        
        with patch.object(auth_service.user_repo, 'get', return_value=sample_user):
            # Act
            user = await auth_service.get_current_user("valid_access_token")
            
            # Assert
            assert user.id == sample_user.id
            assert user.email == sample_user.email
    
    @pytest.mark.asyncio
    @patch('app.services.auth.auth_service.decode_token')
    async def test_get_current_user_invalid_token(self, mock_decode, auth_service):
        """Test getting current user with invalid token."""
        # Arrange
        mock_decode.side_effect = Exception("Invalid token")
        
        # Act & Assert
        with pytest.raises(InvalidTokenError):
            await auth_service.get_current_user("invalid_token")
    
    @pytest.mark.asyncio
    @patch('app.services.auth.auth_service.decode_token')
    async def test_get_current_user_wrong_type(self, mock_decode, auth_service):
        """Test getting current user with refresh token instead of access token."""
        # Arrange
        from app.core.security import TokenType, TokenData
        from datetime import datetime, timezone
        
        mock_token_data = TokenData(
            sub=str(uuid4()),
            type=TokenType.REFRESH,
            exp=datetime.now(timezone.utc) + timedelta(days=7),
            iat=datetime.now(timezone.utc)
        )
        mock_decode.return_value = mock_token_data
        
        # Act & Assert
        with pytest.raises(InvalidTokenError, match="Not an access token"):
            await auth_service.get_current_user("refresh_token")
    
    @pytest.mark.asyncio
    @patch('app.services.auth.auth_service.decode_token')
    async def test_get_current_user_inactive(self, mock_decode, auth_service, sample_user):
        """Test getting current user when user is inactive."""
        # Arrange
        from app.core.security import TokenType, TokenData
        from datetime import datetime, timezone
        
        sample_user.is_active = False
        mock_token_data = TokenData(
            sub=str(sample_user.id),
            type=TokenType.ACCESS,
            exp=datetime.now(timezone.utc) + timedelta(minutes=30),
            iat=datetime.now(timezone.utc)
        )
        mock_decode.return_value = mock_token_data
        
        with patch.object(auth_service.user_repo, 'get', return_value=sample_user):
            # Act & Assert
            with pytest.raises(InvalidCredentialsError):
                await auth_service.get_current_user("valid_token")
    
    # =================================================================
    # Superuser Verification Tests
    # =================================================================
    
    @pytest.mark.asyncio
    async def test_verify_superuser_true(self, auth_service, sample_user):
        """Test verifying superuser returns True for admin."""
        # Arrange
        sample_user.is_superuser = True
        
        # Act
        is_super = await auth_service.verify_superuser(sample_user)
        
        # Assert
        assert is_super is True
    
    @pytest.mark.asyncio
    async def test_verify_superuser_false(self, auth_service, sample_user):
        """Test verifying superuser returns False for regular user."""
        # Arrange
        sample_user.is_superuser = False
        
        # Act
        is_super = await auth_service.verify_superuser(sample_user)
        
        # Assert
        assert is_super is False
