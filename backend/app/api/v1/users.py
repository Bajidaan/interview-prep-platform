"""User management endpoints."""

from fastapi import APIRouter

from app.api.deps import CurrentUser, DbSession
from app.schemas.user import UserResponse, UserUpdate
from app.repositories.user_repository import UserRepository

router = APIRouter()


@router.get("/me", response_model=UserResponse)
async def get_current_user_info(current_user: CurrentUser) -> UserResponse:
    """Get current user information."""
    return UserResponse.model_validate(current_user)


@router.patch("/me", response_model=UserResponse)
async def update_current_user(
    updates: UserUpdate,
    current_user: CurrentUser,
    db: DbSession,
) -> UserResponse:
    """Update current user information."""
    user_repo = UserRepository(db)
    updated_user = await user_repo.update(current_user.id, updates.model_dump(exclude_unset=True))
    return UserResponse.model_validate(updated_user)


@router.delete("/me")
async def delete_current_user(current_user: CurrentUser, db: DbSession) -> dict:
    """Delete current user account."""
    user_repo = UserRepository(db)
    await user_repo.delete(current_user.id)
    return {"message": "User deleted successfully"}
