"""OAuth authentication service for social login integration.

This module implements OAuth2 authentication flows for:
- Google OAuth
- GitHub OAuth
- User account creation and linking
- Existing email conflict resolution
"""

from typing import Optional, Tuple, Dict, Any
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.security import create_access_token, create_refresh_token
from app.core.exceptions import (
    InvalidTokenError,
    EmailAlreadyExistsError,
    InvalidCredentialsError,
    ExternalServiceError,
)
from app.models.user import User
from app.repositories.user_repository import UserRepository
from app.schemas.user import UserCreate
from app.schemas.auth import TokenResponse


class OAuthProvider:
    """OAuth provider enumeration."""
    GOOGLE = "google"
    GITHUB = "github"


class OAuthService:
    """
    OAuth authentication service for social login.
    
    Handles:
    - Google OAuth2 flow
    - GitHub OAuth2 flow
    - User account creation from OAuth
    - Account linking for existing emails
    - Token validation and exchange
    
    Flow:
    1. Frontend redirects user to OAuth provider
    2. Provider redirects back with authorization code
    3. Backend exchanges code for access token
    4. Backend fetches user info from provider
    5. Backend creates or links user account
    6. Backend issues JWT tokens
    
    Example:
        >>> async with get_session() as session:
        ...     oauth_service = OAuthService(session)
        ...     user, tokens = await oauth_service.authenticate_google(code="auth_code")
    """
    
    def __init__(self, session: AsyncSession):
        """
        Initialize OAuth service.
        
        Args:
            session: Async database session
        """
        self.session = session
        self.user_repo = UserRepository(session)
    
    # ========================================================================
    # Google OAuth
    # ========================================================================
    
    async def authenticate_google(
        self,
        code: Optional[str] = None,
        access_token: Optional[str] = None,
    ) -> Tuple[User, TokenResponse]:
        """
        Authenticate user with Google OAuth.
        
        Process:
        1. Exchange code for access token (if code provided)
        2. Fetch user info from Google
        3. Find or create user account
        4. Link OAuth provider to user
        5. Generate JWT tokens
        
        Args:
            code: Authorization code from Google
            access_token: Direct access token (for testing or mobile apps)
            
        Returns:
            Tuple of (User, TokenResponse)
            
        Raises:
            InvalidTokenError: If token exchange fails
            ExternalServiceError: If Google API fails
            
        Example:
            >>> user, tokens = await oauth_service.authenticate_google(code="auth_code")
        """
        # Get access token from code if needed
        if code and not access_token:
            access_token = await self._exchange_google_code(code)
        
        if not access_token:
            raise InvalidTokenError(message="No access token provided")
        
        # Fetch user info from Google
        user_info = await self._fetch_google_user_info(access_token)
        
        # Find or create user
        user = await self._handle_oauth_user(
            provider=OAuthProvider.GOOGLE,
            email=user_info["email"],
            full_name=user_info.get("name"),
            provider_user_id=user_info["id"],
            profile_data=user_info,
        )
        
        # Generate tokens
        tokens = self._generate_tokens(user)
        
        return user, tokens
    
    async def _exchange_google_code(self, code: str) -> str:
        """
        Exchange Google authorization code for access token.
        
        Args:
            code: Authorization code from Google redirect
            
        Returns:
            Access token
            
        Raises:
            ExternalServiceError: If token exchange fails
        """
        # In a real implementation, this would call Google's token endpoint
        # For now, this is a placeholder for the actual HTTP request
        
        # Example implementation (commented out - requires httpx):
        # async with httpx.AsyncClient() as client:
        #     response = await client.post(
        #         "https://oauth2.googleapis.com/token",
        #         data={
        #             "code": code,
        #             "client_id": settings.GOOGLE_CLIENT_ID,
        #             "client_secret": settings.GOOGLE_CLIENT_SECRET,
        #             "redirect_uri": settings.GOOGLE_REDIRECT_URI,
        #             "grant_type": "authorization_code",
        #         }
        #     )
        #     
        #     if response.status_code != 200:
        #         raise ExternalServiceError("Google", "Token exchange failed")
        #     
        #     return response.json()["access_token"]
        
        # Placeholder - in tests, this will be mocked
        raise NotImplementedError("Google OAuth token exchange not implemented in this version")
    
    async def _fetch_google_user_info(self, access_token: str) -> Dict[str, Any]:
        """
        Fetch user information from Google.
        
        Args:
            access_token: Google access token
            
        Returns:
            User info dict with 'id', 'email', 'name', etc.
            
        Raises:
            ExternalServiceError: If API call fails
        """
        # In a real implementation, this would call Google's userinfo endpoint
        # For now, this is a placeholder for the actual HTTP request
        
        # Example implementation (commented out - requires httpx):
        # async with httpx.AsyncClient() as client:
        #     response = await client.get(
        #         "https://www.googleapis.com/oauth2/v2/userinfo",
        #         headers={"Authorization": f"Bearer {access_token}"}
        #     )
        #     
        #     if response.status_code != 200:
        #         raise ExternalServiceError("Google", "Failed to fetch user info")
        #     
        #     return response.json()
        
        # Placeholder - in tests, this will be mocked
        raise NotImplementedError("Google user info fetch not implemented in this version")
    
    # ========================================================================
    # GitHub OAuth
    # ========================================================================
    
    async def authenticate_github(
        self,
        code: Optional[str] = None,
        access_token: Optional[str] = None,
    ) -> Tuple[User, TokenResponse]:
        """
        Authenticate user with GitHub OAuth.
        
        Process:
        1. Exchange code for access token (if code provided)
        2. Fetch user info from GitHub
        3. Find or create user account
        4. Link OAuth provider to user
        5. Generate JWT tokens
        
        Args:
            code: Authorization code from GitHub
            access_token: Direct access token (for testing or mobile apps)
            
        Returns:
            Tuple of (User, TokenResponse)
            
        Raises:
            InvalidTokenError: If token exchange fails
            ExternalServiceError: If GitHub API fails
            
        Example:
            >>> user, tokens = await oauth_service.authenticate_github(code="auth_code")
        """
        # Get access token from code if needed
        if code and not access_token:
            access_token = await self._exchange_github_code(code)
        
        if not access_token:
            raise InvalidTokenError(message="No access token provided")
        
        # Fetch user info from GitHub
        user_info = await self._fetch_github_user_info(access_token)
        
        # GitHub may require fetching email separately if not public
        if not user_info.get("email"):
            user_info["email"] = await self._fetch_github_email(access_token)
        
        # Find or create user
        user = await self._handle_oauth_user(
            provider=OAuthProvider.GITHUB,
            email=user_info["email"],
            full_name=user_info.get("name"),
            provider_user_id=str(user_info["id"]),
            profile_data=user_info,
        )
        
        # Generate tokens
        tokens = self._generate_tokens(user)
        
        return user, tokens
    
    async def _exchange_github_code(self, code: str) -> str:
        """
        Exchange GitHub authorization code for access token.
        
        Args:
            code: Authorization code from GitHub redirect
            
        Returns:
            Access token
            
        Raises:
            ExternalServiceError: If token exchange fails
        """
        # Placeholder - in tests, this will be mocked
        raise NotImplementedError("GitHub OAuth token exchange not implemented in this version")
    
    async def _fetch_github_user_info(self, access_token: str) -> Dict[str, Any]:
        """
        Fetch user information from GitHub.
        
        Args:
            access_token: GitHub access token
            
        Returns:
            User info dict with 'id', 'email', 'name', etc.
            
        Raises:
            ExternalServiceError: If API call fails
        """
        # Placeholder - in tests, this will be mocked
        raise NotImplementedError("GitHub user info fetch not implemented in this version")
    
    async def _fetch_github_email(self, access_token: str) -> str:
        """
        Fetch primary email from GitHub.
        
        GitHub doesn't always return email in user info if it's private.
        This fetches from the emails endpoint.
        
        Args:
            access_token: GitHub access token
            
        Returns:
            Primary verified email address
            
        Raises:
            ExternalServiceError: If API call fails or no verified email found
        """
        # Placeholder - in tests, this will be mocked
        raise NotImplementedError("GitHub email fetch not implemented in this version")
    
    # ========================================================================
    # User Account Handling
    # ========================================================================
    
    async def _handle_oauth_user(
        self,
        provider: str,
        email: str,
        full_name: Optional[str],
        provider_user_id: str,
        profile_data: Dict[str, Any],
    ) -> User:
        """
        Handle OAuth user account creation or linking.
        
        Process:
        1. Check if user exists by email
        2. If exists, link OAuth provider (if not already linked)
        3. If not exists, create new user account
        4. Store OAuth profile data for future reference
        
        Args:
            provider: OAuth provider name (google, github)
            email: User email from OAuth provider
            full_name: User's full name
            provider_user_id: User ID from OAuth provider
            profile_data: Additional profile data from provider
            
        Returns:
            User instance (created or existing)
            
        Raises:
            InvalidCredentialsError: If user exists but is inactive
            
        Example:
            >>> user = await oauth_service._handle_oauth_user(
            ...     provider="google",
            ...     email="user@example.com",
            ...     full_name="John Doe",
            ...     provider_user_id="12345",
            ...     profile_data={"picture": "..."}
            ... )
        """
        # Check if user already exists
        existing_user = await self.user_repo.get_by_email(email)
        
        if existing_user:
            # Validate user is active
            if not existing_user.is_active:
                raise InvalidCredentialsError(message="Account is inactive")
            
            # TODO: In Phase 3, we'll add OAuth provider linking table
            # For now, just return the existing user
            # In the future:
            # - Check if provider is already linked
            # - If not, create oauth_account record
            # - Update last_login timestamp
            
            return existing_user
        
        # Create new user account
        # Generate a secure random password (user won't use it for OAuth login)
        from app.core.security import generate_secure_token
        random_password = generate_secure_token(32)
        
        user_create = UserCreate(
            email=email,
            password=random_password,
            password_confirm=random_password,
            full_name=full_name or email.split("@")[0],  # Use email prefix if no name
        )
        
        user = await self.user_repo.create_user(user_create, commit=True)
        
        # TODO: In Phase 3, add OAuth provider record
        # oauth_account = OAuthAccount(
        #     user_id=user.id,
        #     provider=provider,
        #     provider_user_id=provider_user_id,
        #     profile_data=profile_data,
        # )
        # await session.add(oauth_account)
        # await session.commit()
        
        return user
    
    # ========================================================================
    # Helper Methods
    # ========================================================================
    
    def _generate_tokens(self, user: User) -> TokenResponse:
        """
        Generate access and refresh tokens for user.
        
        Args:
            user: User instance
            
        Returns:
            TokenResponse with access and refresh tokens
        """
        # Create access token
        access_token = create_access_token(
            subject=str(user.id),
            additional_claims={
                "email": user.email,
            }
        )
        
        # Create refresh token
        refresh_token = create_refresh_token(subject=str(user.id))
        
        return TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            token_type="bearer",
            expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,  # Convert to seconds
        )
    
    # ========================================================================
    # Account Linking
    # ========================================================================
    
    async def link_oauth_provider(
        self,
        user_id: UUID,
        provider: str,
        provider_user_id: str,
        access_token: str,
    ) -> User:
        """
        Link an OAuth provider to an existing user account.
        
        This allows users to sign in with multiple OAuth providers
        for the same account.
        
        Args:
            user_id: Existing user ID
            provider: OAuth provider (google, github)
            provider_user_id: User ID from provider
            access_token: Provider access token (to fetch profile)
            
        Returns:
            Updated User instance
            
        Raises:
            UserNotFoundError: If user doesn't exist
            ConflictError: If provider already linked to different account
            
        Example:
            >>> user = await oauth_service.link_oauth_provider(
            ...     user_id=user.id,
            ...     provider="github",
            ...     provider_user_id="12345",
            ...     access_token="github_token"
            ... )
        """
        # Get user
        user = await self.user_repo.get(user_id)
        if not user:
            from app.core.exceptions import UserNotFoundError
            raise UserNotFoundError(identifier=user_id)
        
        # TODO: In Phase 3, implement actual OAuth linking
        # Check if provider is already linked to another account
        # Create oauth_account record
        # Fetch and store profile data
        
        # Placeholder implementation
        return user
    
    async def unlink_oauth_provider(
        self,
        user_id: UUID,
        provider: str,
    ) -> User:
        """
        Unlink an OAuth provider from a user account.
        
        Args:
            user_id: User ID
            provider: OAuth provider to unlink
            
        Returns:
            Updated User instance
            
        Raises:
            UserNotFoundError: If user doesn't exist
            ConflictError: If this is the only auth method and no password is set
            
        Example:
            >>> user = await oauth_service.unlink_oauth_provider(
            ...     user_id=user.id,
            ...     provider="google"
            ... )
        """
        # Get user
        user = await self.user_repo.get(user_id)
        if not user:
            from app.core.exceptions import UserNotFoundError
            raise UserNotFoundError(identifier=user_id)
        
        # TODO: In Phase 3, implement actual OAuth unlinking
        # Check if user has other auth methods (password or other OAuth)
        # If not, prevent unlinking
        # Delete oauth_account record
        
        # Placeholder implementation
        return user
