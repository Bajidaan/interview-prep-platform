"""Authentication endpoints: register, login, token refresh, password reset."""

from fastapi import APIRouter, HTTPException, status

from app.api.deps import DbSession
from app.core.config import settings
from app.core.exceptions import EmailAlreadyExistsError, UserNotFoundError
from app.core.logging import get_logger
from app.schemas.auth import (
    AuthResponse,
    LoginRequest,
    PasswordResetConfirm,
    PasswordResetRequest,
    PasswordResetResponse,
    RefreshTokenRequest,
    RegisterRequest,
    TokenResponse,
)
from app.schemas.user import UserResponse
from app.services.auth import AuthService

logger = get_logger(__name__)
router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
async def register(data: RegisterRequest, db: DbSession) -> AuthResponse:
    """Create an account and return the user with JWT tokens."""
    try:
        user, tokens = await AuthService(db).register(data)
    except EmailAlreadyExistsError as e:
        raise HTTPException(status.HTTP_409_CONFLICT, detail=e.message) from e
    return AuthResponse(user=UserResponse.model_validate(user), tokens=tokens)


@router.post("/login", response_model=AuthResponse)
async def login(data: LoginRequest, db: DbSession) -> AuthResponse:
    """Authenticate with email and password."""
    user, tokens = await AuthService(db).login(data)
    return AuthResponse(user=UserResponse.model_validate(user), tokens=tokens)


@router.post("/refresh", response_model=TokenResponse)
async def refresh_token(data: RefreshTokenRequest, db: DbSession) -> TokenResponse:
    """Exchange a refresh token for a new token pair."""
    return await AuthService(db).refresh_tokens(data.refresh_token)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout() -> None:
    """Tokens are stateless: the client logs out by deleting them."""


@router.post("/password-reset", response_model=PasswordResetResponse)
async def request_password_reset(
    data: PasswordResetRequest, db: DbSession
) -> PasswordResetResponse:
    """
    Request a password reset.

    The answer is the same whether or not the account exists. Email delivery is
    not built yet, so the token is only written to the log, in development with
    DEBUG on.
    """
    try:
        token = await AuthService(db).request_password_reset(data)
        if settings.DEBUG and settings.is_development():
            logger.info(f"Password reset token for {data.email}: {token}")
    except UserNotFoundError:
        pass
    return PasswordResetResponse(message="If that account exists, a password reset was requested.")


@router.post("/password-reset/confirm", response_model=PasswordResetResponse)
async def confirm_password_reset(
    data: PasswordResetConfirm, db: DbSession
) -> PasswordResetResponse:
    """Set a new password using a reset token."""
    await AuthService(db).reset_password(data)
    return PasswordResetResponse(message="Password reset. You can now log in.")
