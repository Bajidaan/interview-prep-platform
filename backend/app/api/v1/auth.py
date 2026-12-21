"""Authentication API endpoints.

This module provides FastAPI routes for:
- User registration
- User login
- Token refresh
- Logout (token invalidation)
- OAuth flows (Google, GitHub)
- Password reset
"""

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status, Query
from fastapi.responses import RedirectResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.db.session import get_session
from app.services.auth.auth_service import AuthService
from app.services.auth.oauth_service import OAuthService, OAuthProvider
from app.schemas.auth import (
    LoginRequest,
    RegisterRequest,
    TokenResponse,
    RefreshTokenRequest,
    PasswordResetRequest,
    PasswordResetConfirm,
    PasswordResetResponse,
)
from app.schemas.user import UserResponse
from app.core.exceptions import (
    EmailAlreadyExistsError,
    InvalidCredentialsError,
    InvalidTokenError,
    UserNotFoundError,
    ExternalServiceError,
)


router = APIRouter(prefix="/auth", tags=["Authentication"])


# ============================================================================
# User Registration & Login
# ============================================================================

@router.post(
    "/register",
    response_model=dict[str, Any],
    status_code=status.HTTP_201_CREATED,
    summary="Register new user",
    description="Register a new user account with email and password",
)
async def register(
    data: RegisterRequest,
    session: AsyncSession = Depends(get_session),
) -> dict[str, Any]:
    """
    Register a new user account.
    
    - **email**: Valid email address (will be verified as unique)
    - **password**: Strong password (min 8 characters)
    - **password_confirm**: Must match password
    - **full_name**: Optional user's full name
    
    Returns user info and JWT tokens.
    
    Raises:
    - 422: Validation error (passwords don't match, weak password, etc.)
    - 409: Email already registered
    """
    try:
        auth_service = AuthService(session)
        user, tokens = await auth_service.register(data)
        
        return {
            "user": UserResponse.model_validate(user),
            "tokens": tokens,
        }
    except EmailAlreadyExistsError as e:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(e.message),
        )


@router.post(
    "/login",
    response_model=dict[str, Any],
    summary="Login user",
    description="Authenticate user with email and password",
)
async def login(
    data: LoginRequest,
    session: AsyncSession = Depends(get_session),
) -> dict[str, Any]:
    """
    Authenticate user and return JWT tokens.
    
    - **email**: User's email address
    - **password**: User's password
    
    Returns user info and JWT tokens.
    
    Raises:
    - 401: Invalid credentials or inactive account
    """
    try:
        auth_service = AuthService(session)
        user, tokens = await auth_service.login(data)
        
        return {
            "user": UserResponse.model_validate(user),
            "tokens": tokens,
        }
    except InvalidCredentialsError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(e.message),
        )


# ============================================================================
# Token Management
# ============================================================================

@router.post(
    "/refresh",
    response_model=TokenResponse,
    summary="Refresh access token",
    description="Get a new access token using a refresh token",
)
async def refresh_token(
    data: RefreshTokenRequest,
    session: AsyncSession = Depends(get_session),
) -> TokenResponse:
    """
    Refresh access token using refresh token.
    
    - **refresh_token**: Valid refresh token
    
    Returns new access and refresh tokens.
    
    Raises:
    - 401: Invalid or expired refresh token
    - 404: User not found
    """
    try:
        auth_service = AuthService(session)
        tokens = await auth_service.refresh_tokens(data.refresh_token)
        return tokens
    except InvalidTokenError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(e.message),
        )
    except UserNotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e.message),
        )


@router.post(
    "/logout",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Logout user",
    description="Invalidate user tokens (client-side action)",
)
async def logout() -> None:
    """
    Logout user by invalidating tokens.
    
    Note: In JWT-based auth, logout is primarily client-side.
    The client should delete stored tokens.
    
    In Phase 3, we can implement server-side token blacklisting
    using Redis for enhanced security.
    
    For now, this endpoint serves as a documentation/convention endpoint.
    """
    # TODO: In Phase 3, implement token blacklisting with Redis
    # - Add token to blacklist/revocation list
    # - Set TTL to token expiration time
    # - Check blacklist in auth middleware
    
    return None


# ============================================================================
# OAuth Flows
# ============================================================================

@router.get(
    "/oauth/{provider}",
    summary="OAuth login redirect",
    description="Redirect to OAuth provider for authentication",
)
async def oauth_login(provider: str) -> RedirectResponse:
    """
    Redirect to OAuth provider for authentication.
    
    - **provider**: OAuth provider (google, github)
    
    Redirects to provider's authorization URL.
    
    Raises:
    - 400: Unsupported OAuth provider
    """
    provider = provider.lower()
    
    if provider == OAuthProvider.GOOGLE:
        # Build Google OAuth URL
        oauth_url = (
            f"https://accounts.google.com/o/oauth2/v2/auth"
            f"?client_id={settings.GOOGLE_CLIENT_ID}"
            f"&redirect_uri={settings.GOOGLE_REDIRECT_URI}"
            f"&response_type=code"
            f"&scope=openid email profile"
            f"&access_type=offline"
            f"&prompt=consent"
        )
        return RedirectResponse(url=oauth_url)
    
    elif provider == OAuthProvider.GITHUB:
        # Build GitHub OAuth URL
        oauth_url = (
            f"https://github.com/login/oauth/authorize"
            f"?client_id={settings.GITHUB_CLIENT_ID}"
            f"&redirect_uri={settings.GITHUB_REDIRECT_URI}"
            f"&scope=user:email"
        )
        return RedirectResponse(url=oauth_url)
    
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported OAuth provider: {provider}",
        )


@router.get(
    "/oauth/{provider}/callback",
    response_model=dict[str, Any],
    summary="OAuth callback handler",
    description="Handle OAuth provider callback and authenticate user",
)
async def oauth_callback(
    provider: str,
    code: str = Query(..., description="Authorization code from OAuth provider"),
    session: AsyncSession = Depends(get_session),
) -> dict[str, Any]:
    """
    Handle OAuth provider callback.
    
    - **provider**: OAuth provider (google, github)
    - **code**: Authorization code from provider
    
    Returns user info and JWT tokens.
    
    Raises:
    - 400: Unsupported provider or invalid code
    - 401: Authentication failed
    - 502: OAuth provider error
    """
    provider = provider.lower()
    oauth_service = OAuthService(session)
    
    try:
        if provider == OAuthProvider.GOOGLE:
            user, tokens = await oauth_service.authenticate_google(code=code)
        elif provider == OAuthProvider.GITHUB:
            user, tokens = await oauth_service.authenticate_github(code=code)
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unsupported OAuth provider: {provider}",
            )
        
        return {
            "user": UserResponse.model_validate(user),
            "tokens": tokens,
        }
    
    except InvalidTokenError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"OAuth authentication failed: {str(e.message)}",
        )
    except InvalidCredentialsError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(e.message),
        )
    except ExternalServiceError as e:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"OAuth provider error: {str(e.message)}",
        )
    except NotImplementedError:
        # OAuth providers not fully implemented yet (placeholder methods)
        raise HTTPException(
            status_code=status.HTTP_501_NOT_IMPLEMENTED,
            detail=f"{provider.title()} OAuth integration is not fully implemented. "
                   "This will be completed in Phase 3 with proper HTTP client integration.",
        )


# ============================================================================
# Password Reset
# ============================================================================

@router.post(
    "/password-reset",
    response_model=PasswordResetResponse,
    summary="Request password reset",
    description="Request a password reset email with reset token",
)
async def request_password_reset(
    data: PasswordResetRequest,
    session: AsyncSession = Depends(get_session),
) -> PasswordResetResponse:
    """
    Request password reset for an email address.
    
    - **email**: User's email address
    
    Returns success message. For security, always returns success
    even if email doesn't exist (to prevent email enumeration).
    
    In production, this would send an email with the reset token.
    """
    try:
        auth_service = AuthService(session)
        reset_token = await auth_service.request_password_reset(data)
        
        # TODO: In Phase 3, send reset email
        # await email_service.send_password_reset_email(
        #     to=data.email,
        #     reset_token=reset_token
        # )
        
        # For now, return the token in response (for testing)
        # In production, this should only return a generic success message
        return PasswordResetResponse(
            message="Password reset email sent successfully. Please check your inbox."
        )
    
    except UserNotFoundError:
        # For security, don't reveal if email exists
        # Return success message anyway
        return PasswordResetResponse(
            message="Password reset email sent successfully. Please check your inbox."
        )


@router.post(
    "/password-reset/confirm",
    response_model=dict[str, str],
    summary="Confirm password reset",
    description="Reset password using reset token from email",
)
async def confirm_password_reset(
    data: PasswordResetConfirm,
    session: AsyncSession = Depends(get_session),
) -> dict[str, str]:
    """
    Reset password using reset token.
    
    - **token**: Password reset token from email
    - **new_password**: New password (min 8 characters)
    - **new_password_confirm**: Must match new_password
    
    Returns success message.
    
    Raises:
    - 401: Invalid or expired reset token
    - 404: User not found
    """
    try:
        auth_service = AuthService(session)
        await auth_service.reset_password(data)
        
        return {
            "message": "Password reset successfully. You can now login with your new password."
        }
    
    except InvalidTokenError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(e.message),
        )
    except UserNotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e.message),
        )


# ============================================================================
# Health Check (for testing)
# ============================================================================

@router.get(
    "/health",
    summary="Health check",
    description="Check if authentication service is running",
)
async def health_check() -> dict[str, str]:
    """
    Health check endpoint for authentication service.
    
    Returns service status.
    """
    return {
        "status": "healthy",
        "service": "authentication",
        "version": "1.0.0",
    }
