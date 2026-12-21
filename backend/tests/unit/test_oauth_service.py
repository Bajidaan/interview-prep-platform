"""Unit tests for OAuthService.

Tests OAuth authentication operations including:
- Google OAuth flow
- GitHub OAuth flow
- User account creation from OAuth
- Account linking scenarios
- Error handling for invalid tokens
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.services.auth.oauth_service import OAuthService, OAuthProvider
from app.core.exceptions import (
    InvalidTokenError,
    InvalidCredentialsError,
    ExternalServiceError,
)


class TestOAuthService:
    """Test suite for OAuthService."""
    
    @pytest.fixture
    def mock_session(self):
        """Create a mock async session."""
        session = AsyncMock(spec=AsyncSession)
        return session
    
    @pytest.fixture
    def oauth_service(self, mock_session):
        """Create OAuthService instance with mock session."""
        return OAuthService(mock_session)
    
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
    def google_user_info(self):
        """Sample Google user info response."""
        return {
            "id": "google_user_123",
            "email": "user@gmail.com",
            "name": "John Doe",
            "picture": "https://example.com/picture.jpg",
            "verified_email": True
        }
    
    @pytest.fixture
    def github_user_info(self):
        """Sample GitHub user info response."""
        return {
            "id": 12345,
            "login": "johndoe",
            "email": "user@github.com",
            "name": "John Doe",
            "avatar_url": "https://example.com/avatar.jpg"
        }
    
    # =================================================================
    # Google OAuth Tests
    # =================================================================
    
    @pytest.mark.asyncio
    async def test_authenticate_google_new_user(
        self, oauth_service, google_user_info
    ):
        """Test Google OAuth authentication for new user."""
        # Arrange
        access_token = "google_access_token"
        
        # Mock the OAuth flow methods
        with patch.object(
            oauth_service, '_fetch_google_user_info', 
            return_value=google_user_info
        ):
            # Mock user_repo to simulate new user
            with patch.object(
                oauth_service.user_repo, 'get_by_email', 
                return_value=None
            ):
                # Mock user creation
                created_user = User(
                    id=uuid4(),
                    email=google_user_info["email"],
                    hashed_password="$2b$12$hashedpassword",
                    full_name=google_user_info["name"],
                    is_active=True,
                    is_superuser=False
                )
                
                with patch.object(
                    oauth_service.user_repo, 'create_user',
                    return_value=created_user
                ):
                    # Act
                    user, tokens = await oauth_service.authenticate_google(
                        access_token=access_token
                    )
                    
                    # Assert
                    assert user.email == google_user_info["email"]
                    assert user.full_name == google_user_info["name"]
                    assert tokens.access_token is not None
                    assert tokens.refresh_token is not None
    
    @pytest.mark.asyncio
    async def test_authenticate_google_existing_user(
        self, oauth_service, google_user_info, sample_user
    ):
        """Test Google OAuth authentication for existing user."""
        # Arrange
        access_token = "google_access_token"
        sample_user.email = google_user_info["email"]
        
        # Mock the OAuth flow methods
        with patch.object(
            oauth_service, '_fetch_google_user_info',
            return_value=google_user_info
        ):
            # Mock user_repo to return existing user
            with patch.object(
                oauth_service.user_repo, 'get_by_email',
                return_value=sample_user
            ):
                # Act
                user, tokens = await oauth_service.authenticate_google(
                    access_token=access_token
                )
                
                # Assert
                assert user.id == sample_user.id
                assert user.email == google_user_info["email"]
                assert tokens.access_token is not None
                assert tokens.refresh_token is not None
    
    @pytest.mark.asyncio
    async def test_authenticate_google_inactive_user(
        self, oauth_service, google_user_info, sample_user
    ):
        """Test Google OAuth authentication with inactive existing user."""
        # Arrange
        access_token = "google_access_token"
        sample_user.email = google_user_info["email"]
        sample_user.is_active = False
        
        # Mock the OAuth flow methods
        with patch.object(
            oauth_service, '_fetch_google_user_info',
            return_value=google_user_info
        ):
            # Mock user_repo to return inactive user
            with patch.object(
                oauth_service.user_repo, 'get_by_email',
                return_value=sample_user
            ):
                # Act & Assert
                with pytest.raises(InvalidCredentialsError, match="Account is inactive"):
                    await oauth_service.authenticate_google(access_token=access_token)
    
    @pytest.mark.asyncio
    async def test_authenticate_google_no_token(self, oauth_service):
        """Test Google OAuth authentication without token."""
        # Act & Assert
        with pytest.raises(InvalidTokenError, match="No access token provided"):
            await oauth_service.authenticate_google()
    
    @pytest.mark.asyncio
    async def test_authenticate_google_with_code(self, oauth_service, google_user_info):
        """Test Google OAuth authentication with authorization code."""
        # Arrange
        code = "google_auth_code"
        access_token = "google_access_token"
        
        # Mock code exchange
        with patch.object(
            oauth_service, '_exchange_google_code',
            return_value=access_token
        ):
            with patch.object(
                oauth_service, '_fetch_google_user_info',
                return_value=google_user_info
            ):
                with patch.object(
                    oauth_service.user_repo, 'get_by_email',
                    return_value=None
                ):
                    created_user = User(
                        id=uuid4(),
                        email=google_user_info["email"],
                        hashed_password="$2b$12$hashedpassword",
                        full_name=google_user_info["name"],
                        is_active=True,
                        is_superuser=False
                    )
                    
                    with patch.object(
                        oauth_service.user_repo, 'create_user',
                        return_value=created_user
                    ):
                        # Act
                        user, tokens = await oauth_service.authenticate_google(code=code)
                        
                        # Assert
                        assert user.email == google_user_info["email"]
    
    # =================================================================
    # GitHub OAuth Tests
    # =================================================================
    
    @pytest.mark.asyncio
    async def test_authenticate_github_new_user(
        self, oauth_service, github_user_info
    ):
        """Test GitHub OAuth authentication for new user."""
        # Arrange
        access_token = "github_access_token"
        
        # Mock the OAuth flow methods
        with patch.object(
            oauth_service, '_fetch_github_user_info',
            return_value=github_user_info
        ):
            # Mock user_repo to simulate new user
            with patch.object(
                oauth_service.user_repo, 'get_by_email',
                return_value=None
            ):
                # Mock user creation
                created_user = User(
                    id=uuid4(),
                    email=github_user_info["email"],
                    hashed_password="$2b$12$hashedpassword",
                    full_name=github_user_info["name"],
                    is_active=True,
                    is_superuser=False
                )
                
                with patch.object(
                    oauth_service.user_repo, 'create_user',
                    return_value=created_user
                ):
                    # Act
                    user, tokens = await oauth_service.authenticate_github(
                        access_token=access_token
                    )
                    
                    # Assert
                    assert user.email == github_user_info["email"]
                    assert user.full_name == github_user_info["name"]
                    assert tokens.access_token is not None
    
    @pytest.mark.asyncio
    async def test_authenticate_github_existing_user(
        self, oauth_service, github_user_info, sample_user
    ):
        """Test GitHub OAuth authentication for existing user."""
        # Arrange
        access_token = "github_access_token"
        sample_user.email = github_user_info["email"]
        
        # Mock the OAuth flow methods
        with patch.object(
            oauth_service, '_fetch_github_user_info',
            return_value=github_user_info
        ):
            # Mock user_repo to return existing user
            with patch.object(
                oauth_service.user_repo, 'get_by_email',
                return_value=sample_user
            ):
                # Act
                user, tokens = await oauth_service.authenticate_github(
                    access_token=access_token
                )
                
                # Assert
                assert user.id == sample_user.id
                assert user.email == github_user_info["email"]
    
    @pytest.mark.asyncio
    async def test_authenticate_github_no_email_in_profile(
        self, oauth_service, github_user_info
    ):
        """Test GitHub OAuth when email is not in public profile."""
        # Arrange
        access_token = "github_access_token"
        github_info_no_email = github_user_info.copy()
        del github_info_no_email["email"]
        primary_email = "private@github.com"
        
        # Mock the OAuth flow methods
        with patch.object(
            oauth_service, '_fetch_github_user_info',
            return_value=github_info_no_email
        ):
            with patch.object(
                oauth_service, '_fetch_github_email',
                return_value=primary_email
            ):
                with patch.object(
                    oauth_service.user_repo, 'get_by_email',
                    return_value=None
                ):
                    created_user = User(
                        id=uuid4(),
                        email=primary_email,
                        hashed_password="$2b$12$hashedpassword",
                        full_name=github_user_info["name"],
                        is_active=True,
                        is_superuser=False
                    )
                    
                    with patch.object(
                        oauth_service.user_repo, 'create_user',
                        return_value=created_user
                    ):
                        # Act
                        user, tokens = await oauth_service.authenticate_github(
                            access_token=access_token
                        )
                        
                        # Assert
                        assert user.email == primary_email
    
    @pytest.mark.asyncio
    async def test_authenticate_github_with_code(
        self, oauth_service, github_user_info
    ):
        """Test GitHub OAuth authentication with authorization code."""
        # Arrange
        code = "github_auth_code"
        access_token = "github_access_token"
        
        # Mock code exchange
        with patch.object(
            oauth_service, '_exchange_github_code',
            return_value=access_token
        ):
            with patch.object(
                oauth_service, '_fetch_github_user_info',
                return_value=github_user_info
            ):
                with patch.object(
                    oauth_service.user_repo, 'get_by_email',
                    return_value=None
                ):
                    created_user = User(
                        id=uuid4(),
                        email=github_user_info["email"],
                        hashed_password="$2b$12$hashedpassword",
                        full_name=github_user_info["name"],
                        is_active=True,
                        is_superuser=False
                    )
                    
                    with patch.object(
                        oauth_service.user_repo, 'create_user',
                        return_value=created_user
                    ):
                        # Act
                        user, tokens = await oauth_service.authenticate_github(code=code)
                        
                        # Assert
                        assert user.email == github_user_info["email"]
    
    # =================================================================
    # Account Linking Tests
    # =================================================================
    
    @pytest.mark.asyncio
    async def test_link_oauth_provider_success(self, oauth_service, sample_user):
        """Test linking OAuth provider to existing account."""
        # Arrange
        with patch.object(oauth_service.user_repo, 'get', return_value=sample_user):
            # Act
            user = await oauth_service.link_oauth_provider(
                user_id=sample_user.id,
                provider=OAuthProvider.GOOGLE,
                provider_user_id="google_123",
                access_token="google_token"
            )
            
            # Assert
            assert user.id == sample_user.id
    
    @pytest.mark.asyncio
    async def test_link_oauth_provider_user_not_found(self, oauth_service):
        """Test linking OAuth provider when user doesn't exist."""
        # Arrange
        from app.core.exceptions import UserNotFoundError
        user_id = uuid4()
        
        with patch.object(oauth_service.user_repo, 'get', return_value=None):
            # Act & Assert
            with pytest.raises(UserNotFoundError):
                await oauth_service.link_oauth_provider(
                    user_id=user_id,
                    provider=OAuthProvider.GOOGLE,
                    provider_user_id="google_123",
                    access_token="google_token"
                )
    
    @pytest.mark.asyncio
    async def test_unlink_oauth_provider_success(self, oauth_service, sample_user):
        """Test unlinking OAuth provider from account."""
        # Arrange
        with patch.object(oauth_service.user_repo, 'get', return_value=sample_user):
            # Act
            user = await oauth_service.unlink_oauth_provider(
                user_id=sample_user.id,
                provider=OAuthProvider.GOOGLE
            )
            
            # Assert
            assert user.id == sample_user.id
    
    @pytest.mark.asyncio
    async def test_unlink_oauth_provider_user_not_found(self, oauth_service):
        """Test unlinking OAuth provider when user doesn't exist."""
        # Arrange
        from app.core.exceptions import UserNotFoundError
        user_id = uuid4()
        
        with patch.object(oauth_service.user_repo, 'get', return_value=None):
            # Act & Assert
            with pytest.raises(UserNotFoundError):
                await oauth_service.unlink_oauth_provider(
                    user_id=user_id,
                    provider=OAuthProvider.GOOGLE
                )
    
    # =================================================================
    # Helper Method Tests
    # =================================================================
    
    @pytest.mark.asyncio
    async def test_handle_oauth_user_new_user(self, oauth_service, google_user_info):
        """Test handling OAuth user when creating new account."""
        # Arrange
        with patch.object(oauth_service.user_repo, 'get_by_email', return_value=None):
            created_user = User(
                id=uuid4(),
                email=google_user_info["email"],
                hashed_password="$2b$12$hashedpassword",
                full_name=google_user_info["name"],
                is_active=True,
                is_superuser=False
            )
            
            with patch.object(
                oauth_service.user_repo, 'create_user',
                return_value=created_user
            ):
                # Act
                user = await oauth_service._handle_oauth_user(
                    provider=OAuthProvider.GOOGLE,
                    email=google_user_info["email"],
                    full_name=google_user_info["name"],
                    provider_user_id=google_user_info["id"],
                    profile_data=google_user_info
                )
                
                # Assert
                assert user.email == google_user_info["email"]
                assert user.full_name == google_user_info["name"]
    
    @pytest.mark.asyncio
    async def test_handle_oauth_user_existing_active(
        self, oauth_service, sample_user, google_user_info
    ):
        """Test handling OAuth user when account already exists and is active."""
        # Arrange
        sample_user.email = google_user_info["email"]
        
        with patch.object(
            oauth_service.user_repo, 'get_by_email',
            return_value=sample_user
        ):
            # Act
            user = await oauth_service._handle_oauth_user(
                provider=OAuthProvider.GOOGLE,
                email=google_user_info["email"],
                full_name=google_user_info["name"],
                provider_user_id=google_user_info["id"],
                profile_data=google_user_info
            )
            
            # Assert
            assert user.id == sample_user.id
            assert user.email == google_user_info["email"]
    
    @pytest.mark.asyncio
    async def test_handle_oauth_user_existing_inactive(
        self, oauth_service, sample_user, google_user_info
    ):
        """Test handling OAuth user when account exists but is inactive."""
        # Arrange
        sample_user.email = google_user_info["email"]
        sample_user.is_active = False
        
        with patch.object(
            oauth_service.user_repo, 'get_by_email',
            return_value=sample_user
        ):
            # Act & Assert
            with pytest.raises(InvalidCredentialsError, match="Account is inactive"):
                await oauth_service._handle_oauth_user(
                    provider=OAuthProvider.GOOGLE,
                    email=google_user_info["email"],
                    full_name=google_user_info["name"],
                    provider_user_id=google_user_info["id"],
                    profile_data=google_user_info
                )
    
    @pytest.mark.asyncio
    async def test_handle_oauth_user_no_name(self, oauth_service, google_user_info):
        """Test handling OAuth user when no full name is provided."""
        # Arrange
        with patch.object(oauth_service.user_repo, 'get_by_email', return_value=None):
            created_user = User(
                id=uuid4(),
                email=google_user_info["email"],
                hashed_password="$2b$12$hashedpassword",
                full_name=google_user_info["email"].split("@")[0],
                is_active=True,
                is_superuser=False
            )
            
            with patch.object(
                oauth_service.user_repo, 'create_user',
                return_value=created_user
            ):
                # Act
                user = await oauth_service._handle_oauth_user(
                    provider=OAuthProvider.GOOGLE,
                    email=google_user_info["email"],
                    full_name=None,  # No name provided
                    provider_user_id=google_user_info["id"],
                    profile_data=google_user_info
                )
                
                # Assert
                assert user.email == google_user_info["email"]
                # Should use email prefix as name
                assert user.full_name == google_user_info["email"].split("@")[0]
