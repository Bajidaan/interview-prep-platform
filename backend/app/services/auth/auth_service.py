"""Authentication service for user registration, login, and token management.

This module implements the business logic for:
- User registration with validation
- Email/password authentication
- JWT token generation and refresh
- Password reset flow
"""

from datetime import datetime, timedelta
from typing import Optional, Tuple
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.security import (
    create_access_token,
    create_refresh_token,
    verify_password,
    hash_password,
    decode_token,
)
from app.core.exceptions import (
    InvalidCredentialsError,
    EmailAlreadyExistsError,
    InvalidTokenError,
    UserNotFoundError,
)
from app.models.user import User
from app.repositories.user_repository import UserRepository
from app.schemas.user import UserCreate, UserResponse
from app.schemas.auth import (
    TokenResponse,
    LoginRequest,
    RegisterRequest,
    PasswordResetRequest,
    PasswordResetConfirm,
)


class AuthService:
    """
    Authentication service handling user auth operations.
    
    Provides:
    - User registration with email validation
    - Login with password verification
    - JWT token generation (access + refresh)
    - Token refresh mechanism
    - Password reset with token validation
    
    Example:
        >>> async with get_session() as session:
        ...     auth_service = AuthService(session)
        ...     tokens = await auth_service.register(register_data)
    """
    
    def __init__(self, session: AsyncSession):
        """
        Initialize authentication service.
        
        Args:
            session: Async database session
        """
        self.session = session
        self.user_repo = UserRepository(session)
    
    # ========================================================================
    # User Registration
    # ========================================================================
    
    async def register(
        self,
        register_data: RegisterRequest,
    ) -> Tuple[User, TokenResponse]:
        """
        Register a new user account.
        
        Process:
        1. Validate email is unique
        2. Create user with hashed password
        3. Generate JWT tokens
        4. Return user and tokens
        
        Args:
            register_data: Registration data with email, password, etc.
            
        Returns:
            Tuple of (User, TokenResponse)
            
        Raises:
            EmailAlreadyExistsError: If email is already registered
            
        Example:
            >>> data = RegisterRequest(
            ...     email="user@example.com",
            ...     password="SecurePass123!",
            ...     password_confirm="SecurePass123!",
            ...     full_name="John Doe"
            ... )
            >>> user, tokens = await auth_service.register(data)
        """
        # Check if email already exists
        if await self.user_repo.email_exists(register_data.email):
            raise EmailAlreadyExistsError(email=register_data.email)
        
        # Create user with hashed password
        user_create = UserCreate(
            email=register_data.email,
            password=register_data.password,
            password_confirm=register_data.password_confirm,
            full_name=register_data.full_name,
        )
        
        user = await self.user_repo.create_user(user_create, commit=True)
        
        # Generate tokens
        tokens = self._generate_tokens(user)
        
        return user, tokens
    
    # ========================================================================
    # User Login
    # ========================================================================
    
    async def login(
        self,
        login_data: LoginRequest,
    ) -> Tuple[User, TokenResponse]:
        """
        Authenticate user with email and password.
        
        Process:
        1. Find user by email
        2. Verify password
        3. Check if user is active
        4. Generate JWT tokens
        5. Return user and tokens
        
        Args:
            login_data: Login credentials (email, password)
            
        Returns:
            Tuple of (User, TokenResponse)
            
        Raises:
            InvalidCredentialsError: If email/password is incorrect or user inactive
            
        Example:
            >>> data = LoginRequest(
            ...     email="user@example.com",
            ...     password="SecurePass123!"
            ... )
            >>> user, tokens = await auth_service.login(data)
        """
        # Get user by email
        user = await self.user_repo.get_by_email(login_data.email)
        
        # Validate user exists
        if not user:
            raise InvalidCredentialsError()
        
        # Validate user is active
        if not user.is_active:
            raise InvalidCredentialsError(message="Account is inactive")
        
        # Verify password
        if not verify_password(login_data.password, user.hashed_password):
            raise InvalidCredentialsError()
        
        # Generate tokens
        tokens = self._generate_tokens(user)
        
        return user, tokens
    
    # ========================================================================
    # Token Refresh
    # ========================================================================
    
    async def refresh_tokens(
        self,
        refresh_token: str,
    ) -> TokenResponse:
        """
        Generate new access token using refresh token.
        
        Process:
        1. Decode and validate refresh token
        2. Verify user exists and is active
        3. Generate new access token (and optionally new refresh token)
        4. Return new tokens
        
        Args:
            refresh_token: Valid refresh token
            
        Returns:
            New TokenResponse with access token
            
        Raises:
            InvalidTokenError: If token is invalid or expired
            UserNotFoundError: If user no longer exists
            InvalidCredentialsError: If user is inactive
            
        Example:
            >>> new_tokens = await auth_service.refresh_tokens(refresh_token)
        """
        # Decode refresh token
        try:
            token_data = decode_token(refresh_token)
        except Exception as e:
            raise InvalidTokenError(message=f"Invalid refresh token: {str(e)}")
        
        # Validate token type
        if token_data.type.value != "refresh":
            raise InvalidTokenError(message="Not a refresh token")
        
        # Get user ID from token
        user_id_str = token_data.sub
        if not user_id_str:
            raise InvalidTokenError(message="Invalid token payload")
        
        try:
            user_id = UUID(user_id_str)
        except ValueError:
            raise InvalidTokenError(message="Invalid user ID in token")
        
        # Get user from database
        user = await self.user_repo.get(user_id)
        
        if not user:
            raise UserNotFoundError(identifier=user_id)
        
        # Validate user is active
        if not user.is_active:
            raise InvalidCredentialsError(message="Account is inactive")
        
        # Generate new tokens
        tokens = self._generate_tokens(user)
        
        return tokens
    
    # ========================================================================
    # Password Reset
    # ========================================================================
    
    async def request_password_reset(
        self,
        reset_data: PasswordResetRequest,
    ) -> str:
        """
        Generate password reset token for user.
        
        Process:
        1. Find user by email
        2. Generate short-lived reset token
        3. Return token (to be sent via email)
        
        Args:
            reset_data: Email for password reset
            
        Returns:
            Password reset token
            
        Raises:
            UserNotFoundError: If email doesn't exist (or silently succeed for security)
            
        Example:
            >>> reset_token = await auth_service.request_password_reset(
            ...     PasswordResetRequest(email="user@example.com")
            ... )
            >>> # Send reset_token via email
        """
        # Get user by email
        user = await self.user_repo.get_by_email(reset_data.email)
        
        # For security, don't reveal if email exists
        # In production, always send email but only with valid token if user exists
        if not user:
            # Return dummy token (or handle silently)
            # In real app, you'd still send email saying "if account exists..."
            raise UserNotFoundError(identifier=reset_data.email)
        
        # Generate reset token (short-lived, 1 hour)
        reset_token = create_access_token(
            subject=str(user.id),
            expires_delta=timedelta(hours=1),
            additional_claims={
                "email": user.email,
            }
        )
        
        return reset_token
    
    async def reset_password(
        self,
        reset_data: PasswordResetConfirm,
    ) -> User:
        """
        Reset user password with valid token.
        
        Process:
        1. Decode and validate reset token
        2. Get user from token
        3. Update password
        4. Return updated user
        
        Args:
            reset_data: Reset token and new password
            
        Returns:
            Updated User instance
            
        Raises:
            InvalidTokenError: If token is invalid or expired
            UserNotFoundError: If user no longer exists
            
        Example:
            >>> user = await auth_service.reset_password(
            ...     PasswordResetConfirm(
            ...         token="reset_token_here",
            ...         new_password="NewSecurePass123!",
            ...         new_password_confirm="NewSecurePass123!"
            ...     )
            ... )
        """
        # Decode reset token
        try:
            token_data = decode_token(reset_data.token)
        except Exception as e:
            raise InvalidTokenError(message=f"Invalid reset token: {str(e)}")
        
        # Validate token type (password reset tokens are access tokens with additional claims)
        if token_data.type.value != "access":
            raise InvalidTokenError(message="Not a password reset token")
        
        # Get user ID from token
        user_id_str = token_data.sub
        if not user_id_str:
            raise InvalidTokenError(message="Invalid token payload")
        
        try:
            user_id = UUID(user_id_str)
        except ValueError:
            raise InvalidTokenError(message="Invalid user ID in token")
        
        # Get user from database
        user = await self.user_repo.get(user_id)
        
        if not user:
            raise UserNotFoundError(identifier=user_id)
        
        # Update password
        user = await self.user_repo.update_password(
            user_id=user_id,
            new_password=reset_data.new_password,
            commit=True,
        )
        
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
    # User Verification
    # ========================================================================
    
    async def get_current_user(self, token: str) -> User:
        """
        Get current user from access token.
        
        Args:
            token: JWT access token
            
        Returns:
            Current User instance
            
        Raises:
            InvalidTokenError: If token is invalid
            UserNotFoundError: If user doesn't exist
            InvalidCredentialsError: If user is inactive
            
        Example:
            >>> user = await auth_service.get_current_user(access_token)
        """
        # Decode token
        try:
            token_data = decode_token(token)
        except Exception as e:
            raise InvalidTokenError(message=f"Invalid token: {str(e)}")
        
        # Validate token type
        if token_data.type.value != "access":
            raise InvalidTokenError(message="Not an access token")
        
        # Get user ID
        user_id_str = token_data.sub
        if not user_id_str:
            raise InvalidTokenError(message="Invalid token payload")
        
        try:
            user_id = UUID(user_id_str)
        except ValueError:
            raise InvalidTokenError(message="Invalid user ID in token")
        
        # Get user
        user = await self.user_repo.get(user_id)
        
        if not user:
            raise UserNotFoundError(identifier=user_id)
        
        # Check if active
        if not user.is_active:
            raise InvalidCredentialsError(message="Account is inactive")
        
        return user
    
    async def verify_superuser(self, user: User) -> bool:
        """
        Verify if user is a superuser.
        
        Args:
            user: User instance
            
        Returns:
            True if superuser, False otherwise
        """
        return user.is_superuser
