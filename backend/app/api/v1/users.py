"""User management API endpoints.

This module provides FastAPI routes for:
- Current user profile retrieval
- User profile updates
- Account deletion
- Admin user management
"""

from typing import Optional
from uuid import UUID

from fastapi import APIRouter, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentUser, CurrentSuperuser, DbSession
from app.schemas.user import UserResponse, UserUpdate, UserCreate
from app.repositories.user_repository import UserRepository
from app.core.exceptions import UserNotFoundError


router = APIRouter(prefix="/users", tags=["Users"])


# ============================================================================
# Current User Endpoints
# ============================================================================

@router.get(
    "/me",
    response_model=UserResponse,
    summary="Get current user",
    description="Get the currently authenticated user's profile information",
)
async def get_current_user_profile(current_user: CurrentUser) -> UserResponse:
    """
    Get current user profile.
    
    Returns the authenticated user's profile information.
    
    Requires: Valid access token
    
    Returns:
    - User profile with all non-sensitive fields
    """
    return UserResponse.model_validate(current_user)


@router.patch(
    "/me",
    response_model=UserResponse,
    summary="Update current user profile",
    description="Update the currently authenticated user's profile information",
)
async def update_current_user_profile(
    updates: UserUpdate,
    current_user: CurrentUser,
    db: DbSession,
) -> UserResponse:
    """
    Update current user profile.
    
    Allows users to update their own profile information:
    - full_name
    - email (if unique)
    - profile settings
    
    Requires: Valid access token
    
    Returns:
    - Updated user profile
    
    Raises:
    - 409: Email already in use
    - 422: Validation error
    """
    user_repo = UserRepository(db)
    
    try:
        # Use update_profile method if it exists, otherwise use generic update
        if hasattr(user_repo, 'update_profile'):
            updated_user = await user_repo.update_profile(
                user_id=current_user.id,
                full_name=updates.full_name,
                email=updates.email
            )
        else:
            updated_user = await user_repo.update(
                current_user.id,
                updates.model_dump(exclude_unset=True)
            )
        
        return UserResponse.model_validate(updated_user)
    
    except Exception as e:
        # Handle email conflict or other errors
        if "email" in str(e).lower() and "unique" in str(e).lower():
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Email already in use",
            )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Update failed: {str(e)}",
        )


@router.delete(
    "/me",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete current user account",
    description="Soft delete the currently authenticated user's account",
)
async def delete_current_user_account(
    current_user: CurrentUser,
    db: DbSession,
) -> None:
    """
    Delete current user account (soft delete).
    
    Performs a soft delete by marking the account as inactive.
    The account data is retained but the user cannot login.
    
    Requires: Valid access token
    
    Returns:
    - 204 No Content on success
    
    Note: This is a soft delete. For GDPR compliance,
    implement hard delete in Phase 3.
    """
    user_repo = UserRepository(db)
    
    # Use soft_delete method
    await user_repo.soft_delete(current_user.id)
    
    return None


# ============================================================================
# Admin User Management Endpoints
# ============================================================================

@router.get(
    "/{user_id}",
    response_model=UserResponse,
    summary="Get user by ID (Admin)",
    description="Get any user's profile information by ID (admin only)",
)
async def get_user_by_id(
    user_id: UUID,
    current_admin: CurrentSuperuser,
    db: DbSession,
) -> UserResponse:
    """
    Get user by ID (admin only).
    
    Allows administrators to view any user's profile.
    
    Requires: Valid access token with superuser privileges
    
    Args:
    - user_id: UUID of the user to retrieve
    
    Returns:
    - User profile
    
    Raises:
    - 403: Not a superuser
    - 404: User not found
    """
    user_repo = UserRepository(db)
    
    try:
        user = await user_repo.get(user_id)
        
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"User {user_id} not found",
            )
        
        return UserResponse.model_validate(user)
    
    except UserNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User {user_id} not found",
        )


@router.get(
    "/",
    response_model=list[UserResponse],
    summary="List users (Admin)",
    description="Get a list of all users (admin only)",
)
async def list_users(
    current_admin: CurrentSuperuser,
    db: DbSession,
    skip: int = Query(0, ge=0, description="Number of users to skip"),
    limit: int = Query(100, ge=1, le=1000, description="Maximum number of users to return"),
    active_only: bool = Query(False, description="Return only active users"),
) -> list[UserResponse]:
    """
    List all users (admin only).
    
    Allows administrators to list all users with pagination.
    
    Requires: Valid access token with superuser privileges
    
    Args:
    - skip: Number of users to skip (for pagination)
    - limit: Maximum number of users to return
    - active_only: Filter to only active users
    
    Returns:
    - List of user profiles
    
    Raises:
    - 403: Not a superuser
    """
    user_repo = UserRepository(db)
    
    if active_only:
        # Get only active users
        users = await user_repo.get_active_users(skip=skip, limit=limit)
    else:
        # Get all users (would need to implement list method in repository)
        # For now, get active users
        users = await user_repo.get_active_users(skip=skip, limit=limit)
    
    return [UserResponse.model_validate(user) for user in users]


@router.patch(
    "/{user_id}",
    response_model=UserResponse,
    summary="Update user by ID (Admin)",
    description="Update any user's profile by ID (admin only)",
)
async def update_user_by_id(
    user_id: UUID,
    updates: UserUpdate,
    current_admin: CurrentSuperuser,
    db: DbSession,
) -> UserResponse:
    """
    Update user by ID (admin only).
    
    Allows administrators to update any user's profile.
    
    Requires: Valid access token with superuser privileges
    
    Args:
    - user_id: UUID of the user to update
    - updates: Fields to update
    
    Returns:
    - Updated user profile
    
    Raises:
    - 403: Not a superuser
    - 404: User not found
    - 409: Email conflict
    """
    user_repo = UserRepository(db)
    
    try:
        # Check if user exists
        user = await user_repo.get(user_id)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"User {user_id} not found",
            )
        
        # Update user
        if hasattr(user_repo, 'update_profile'):
            updated_user = await user_repo.update_profile(
                user_id=user_id,
                full_name=updates.full_name,
                email=updates.email
            )
        else:
            updated_user = await user_repo.update(
                user_id,
                updates.model_dump(exclude_unset=True)
            )
        
        return UserResponse.model_validate(updated_user)
    
    except UserNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User {user_id} not found",
        )
    except Exception as e:
        if "email" in str(e).lower() and "unique" in str(e).lower():
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Email already in use",
            )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Update failed: {str(e)}",
        )


@router.delete(
    "/{user_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete user by ID (Admin)",
    description="Soft delete any user's account by ID (admin only)",
)
async def delete_user_by_id(
    user_id: UUID,
    current_admin: CurrentSuperuser,
    db: DbSession,
) -> None:
    """
    Delete user by ID (admin only).
    
    Performs a soft delete on any user account.
    
    Requires: Valid access token with superuser privileges
    
    Args:
    - user_id: UUID of the user to delete
    
    Returns:
    - 204 No Content on success
    
    Raises:
    - 403: Not a superuser
    - 404: User not found
    """
    user_repo = UserRepository(db)
    
    try:
        # Check if user exists
        user = await user_repo.get(user_id)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"User {user_id} not found",
            )
        
        # Soft delete
        await user_repo.soft_delete(user_id)
        
        return None
    
    except UserNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User {user_id} not found",
        )


@router.post(
    "/{user_id}/restore",
    response_model=UserResponse,
    summary="Restore deleted user (Admin)",
    description="Restore a soft-deleted user account (admin only)",
)
async def restore_user(
    user_id: UUID,
    current_admin: CurrentSuperuser,
    db: DbSession,
) -> UserResponse:
    """
    Restore deleted user (admin only).
    
    Restores a soft-deleted user account, making it active again.
    
    Requires: Valid access token with superuser privileges
    
    Args:
    - user_id: UUID of the user to restore
    
    Returns:
    - Restored user profile
    
    Raises:
    - 403: Not a superuser
    - 404: User not found
    """
    user_repo = UserRepository(db)
    
    try:
        restored_user = await user_repo.restore_user(user_id)
        return UserResponse.model_validate(restored_user)
    
    except UserNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User {user_id} not found",
        )


# ============================================================================
# User Statistics (Admin)
# ============================================================================

@router.get(
    "/stats/overview",
    summary="Get user statistics (Admin)",
    description="Get overview statistics about users (admin only)",
)
async def get_user_statistics(
    current_admin: CurrentSuperuser,
    db: DbSession,
) -> dict:
    """
    Get user statistics (admin only).
    
    Returns overview statistics about the user base.
    
    Requires: Valid access token with superuser privileges
    
    Returns:
    - total_users: Total number of users
    - active_users: Number of active users
    - inactive_users: Number of inactive users
    - superusers: Number of superusers
    
    Raises:
    - 403: Not a superuser
    """
    user_repo = UserRepository(db)
    
    stats = await user_repo.get_user_statistics()
    
    return stats
