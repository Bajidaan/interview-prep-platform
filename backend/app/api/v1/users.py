"""User profile and admin user management endpoints."""

from typing import Any
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query, status

from app.api.deps import CurrentSuperuser, CurrentUser, DbSession
from app.core.exceptions import UserNotFoundError
from app.models.user import User
from app.repositories.user_repository import UserRepository
from app.schemas.user import UserResponse, UserUpdate

router = APIRouter(prefix="/users", tags=["Users"])


async def _apply_update(repo: UserRepository, user: User, updates: UserUpdate) -> UserResponse:
    """Update a profile, rejecting an email that belongs to someone else."""
    if updates.email:
        owner = await repo.get_by_email(updates.email)
        if owner and owner.id != user.id:
            raise HTTPException(status.HTTP_409_CONFLICT, detail="Email already in use")

    changes = updates.model_dump(exclude_unset=True)
    # Name and email are required columns, so null means "leave unchanged".
    for field in ("full_name", "email"):
        if field in changes and changes[field] is None:
            del changes[field]
    updated = await repo.update(db_obj=user, obj_in=changes)
    return UserResponse.model_validate(updated)


async def _get_user(repo: UserRepository, user_id: UUID) -> User:
    user = await repo.get(user_id)
    if user is None:
        raise UserNotFoundError(user_id)
    return user


@router.get("/me", response_model=UserResponse)
async def get_current_user_profile(current_user: CurrentUser) -> UserResponse:
    """Get the authenticated user's profile."""
    return UserResponse.model_validate(current_user)


@router.patch("/me", response_model=UserResponse)
async def update_current_user_profile(
    updates: UserUpdate, current_user: CurrentUser, db: DbSession
) -> UserResponse:
    """Update the authenticated user's profile."""
    return await _apply_update(UserRepository(db), current_user, updates)


@router.delete("/me", status_code=status.HTTP_204_NO_CONTENT)
async def delete_current_user_account(current_user: CurrentUser, db: DbSession) -> None:
    """Deactivate the authenticated user's account (soft delete)."""
    await UserRepository(db).soft_delete(current_user.id)


@router.get("", response_model=list[UserResponse])
async def list_users(
    current_admin: CurrentSuperuser,
    db: DbSession,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    active_only: bool = Query(False),
) -> list[UserResponse]:
    """List users (admin only)."""
    filters: dict[str, Any] = {"is_active": True} if active_only else {}
    users = await UserRepository(db).get_multi(skip=skip, limit=limit, **filters)
    return [UserResponse.model_validate(user) for user in users]


@router.get("/stats/overview")
async def get_user_statistics(current_admin: CurrentSuperuser, db: DbSession) -> dict[str, int]:
    """Get user counts (admin only)."""
    return await UserRepository(db).get_user_statistics()


@router.get("/{user_id}", response_model=UserResponse)
async def get_user_by_id(
    user_id: UUID, current_admin: CurrentSuperuser, db: DbSession
) -> UserResponse:
    """Get any user (admin only)."""
    return UserResponse.model_validate(await _get_user(UserRepository(db), user_id))


@router.patch("/{user_id}", response_model=UserResponse)
async def update_user_by_id(
    user_id: UUID, updates: UserUpdate, current_admin: CurrentSuperuser, db: DbSession
) -> UserResponse:
    """Update any user's profile (admin only)."""
    repo = UserRepository(db)
    return await _apply_update(repo, await _get_user(repo, user_id), updates)


@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_user_by_id(
    user_id: UUID, current_admin: CurrentSuperuser, db: DbSession
) -> None:
    """Deactivate any user (admin only)."""
    if await UserRepository(db).soft_delete(user_id) is None:
        raise UserNotFoundError(user_id)


@router.post("/{user_id}/restore", response_model=UserResponse)
async def restore_user(
    user_id: UUID, current_admin: CurrentSuperuser, db: DbSession
) -> UserResponse:
    """Reactivate a soft-deleted user (admin only)."""
    user = await UserRepository(db).restore_user(user_id)
    if user is None:
        raise UserNotFoundError(user_id)
    return UserResponse.model_validate(user)
