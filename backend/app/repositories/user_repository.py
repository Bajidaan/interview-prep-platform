"""User repository for user-specific data access operations.

This module provides a specialized repository for User model operations,
extending the base repository with user-specific functionality:
- Get user by email
- Create user with hashed password
- Soft delete support
- Authentication-related queries
"""

from typing import Optional
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import hash_password
from app.models.user import User
from app.repositories.base import BaseRepository
from app.schemas.user import UserCreate, UserUpdate


class UserRepository(BaseRepository[User, UserCreate, UserUpdate]):
    """
    User-specific repository with authentication and profile management.
    
    Extends BaseRepository to provide:
    - Email-based user lookup
    - Password hashing on creation
    - Soft delete functionality
    - Active user filtering
    
    Example:
        >>> async with get_session() as session:
        ...     repo = UserRepository(session)
        ...     user = await repo.get_by_email("test@example.com")
    """
    
    def __init__(self, session: AsyncSession):
        """
        Initialize user repository.
        
        Args:
            session: Async database session
        """
        super().__init__(User, session)
    
    # ========================================================================
    # Email-based Queries
    # ========================================================================
    
    async def get_by_email(self, email: str) -> Optional[User]:
        """
        Get user by email address.
        
        Args:
            email: User's email address (case-insensitive)
            
        Returns:
            User instance or None if not found
            
        Example:
            >>> user = await repo.get_by_email("test@example.com")
            >>> if user:
            ...     print(user.full_name)
        """
        # Not ilike: "_" and "%" in an email would act as wildcards
        query = select(User).where(func.lower(User.email) == email.lower())
        result = await self.session.execute(query)
        return result.scalar_one_or_none()
    
    async def email_exists(self, email: str) -> bool:
        """
        Check if email already exists in database.
        
        Args:
            email: Email address to check
            
        Returns:
            True if email exists, False otherwise
            
        Example:
            >>> if await repo.email_exists("test@example.com"):
            ...     raise EmailAlreadyExistsError()
        """
        user = await self.get_by_email(email)
        return user is not None
    
    # ========================================================================
    # User Creation with Password Hashing
    # ========================================================================
    
    async def create_user(
        self,
        user_data: UserCreate,
        *,
        commit: bool = True,
    ) -> User:
        """
        Create a new user with hashed password.
        
        Automatically hashes the password before storing.
        
        Args:
            user_data: User creation data (with plain text password)
            commit: Whether to commit the transaction
            
        Returns:
            Created User instance with hashed password
            
        Raises:
            ValueError: If email already exists
            
        Example:
            >>> user_data = UserCreate(
            ...     email="test@example.com",
            ...     password="SecurePass123!",
            ...     full_name="Test User"
            ... )
            >>> user = await repo.create_user(user_data)
        """
        # Check if email already exists
        if await self.email_exists(user_data.email):
            raise ValueError(f"Email {user_data.email} already exists")
        
        # Hash password
        hashed_password = hash_password(user_data.password)
        
        # Create user dict without password
        user_dict = user_data.model_dump(exclude={"password"})
        user_dict["hashed_password"] = hashed_password
        
        # Create user
        user = await self.create(user_dict, commit=commit)
        
        return user
    
    # ========================================================================
    # Active User Queries
    # ========================================================================
    
    async def get_active_users(
        self,
        *,
        skip: int = 0,
        limit: int = 100,
    ) -> list[User]:
        """
        Get all active (non-deleted) users.
        
        Args:
            skip: Number of records to skip
            limit: Maximum number of records to return
            
        Returns:
            List of active users
            
        Example:
            >>> active_users = await repo.get_active_users(limit=10)
        """
        return await self.get_multi(skip=skip, limit=limit, is_active=True)
    
    async def count_active_users(self) -> int:
        """
        Count all active users.
        
        Returns:
            Number of active users
            
        Example:
            >>> count = await repo.count_active_users()
        """
        return await self.count(is_active=True)
    
    # ========================================================================
    # Soft Delete
    # ========================================================================
    
    async def soft_delete(
        self,
        user_id: UUID,
        *,
        commit: bool = True,
    ) -> Optional[User]:
        """
        Soft delete a user (mark as inactive instead of deleting).
        
        Sets is_active to False instead of removing from database.
        This preserves data integrity and allows for account recovery.
        
        Args:
            user_id: User's UUID
            commit: Whether to commit the transaction
            
        Returns:
            Soft-deleted User instance or None if not found
            
        Example:
            >>> user = await repo.soft_delete(user_id)
            >>> assert user.is_active is False
        """
        user = await self.get(user_id)
        if not user:
            return None
        
        # Update is_active to False
        update_data = {"is_active": False}
        return await self.update(
            db_obj=user,
            obj_in=update_data,
            commit=commit
        )
    
    async def restore_user(
        self,
        user_id: UUID,
        *,
        commit: bool = True,
    ) -> Optional[User]:
        """
        Restore a soft-deleted user.
        
        Sets is_active back to True.
        
        Args:
            user_id: User's UUID
            commit: Whether to commit the transaction
            
        Returns:
            Restored User instance or None if not found
            
        Example:
            >>> user = await repo.restore_user(user_id)
            >>> assert user.is_active is True
        """
        user = await self.get(user_id)
        if not user:
            return None
        
        # Update is_active to True
        update_data = {"is_active": True}
        return await self.update(
            db_obj=user,
            obj_in=update_data,
            commit=commit
        )
    
    # ========================================================================
    # Superuser Queries
    # ========================================================================
    
    async def get_superusers(
        self,
        *,
        skip: int = 0,
        limit: int = 100,
    ) -> list[User]:
        """
        Get all superuser accounts.
        
        Args:
            skip: Number of records to skip
            limit: Maximum number of records to return
            
        Returns:
            List of superuser accounts
            
        Example:
            >>> admins = await repo.get_superusers()
        """
        return await self.get_multi(
            skip=skip,
            limit=limit,
            is_superuser=True,
            is_active=True
        )
    
    async def is_superuser(self, user_id: UUID) -> bool:
        """
        Check if user is a superuser.
        
        Args:
            user_id: User's UUID
            
        Returns:
            True if user is superuser, False otherwise
            
        Example:
            >>> if await repo.is_superuser(user_id):
            ...     # Allow admin action
        """
        user = await self.get(user_id)
        if not user:
            return False
        return user.is_superuser
    
    # ========================================================================
    # Profile Update
    # ========================================================================
    
    async def update_profile(
        self,
        user_id: UUID,
        profile_data: UserUpdate,
        *,
        commit: bool = True,
    ) -> Optional[User]:
        """
        Update user profile information.
        
        Args:
            user_id: User's UUID
            profile_data: Profile update data
            commit: Whether to commit the transaction
            
        Returns:
            Updated User instance or None if not found
            
        Example:
            >>> update_data = UserUpdate(full_name="New Name")
            >>> user = await repo.update_profile(user_id, update_data)
        """
        user = await self.get(user_id)
        if not user:
            return None
        
        return await self.update(
            db_obj=user,
            obj_in=profile_data,
            commit=commit
        )
    
    # ========================================================================
    # Password Update
    # ========================================================================
    
    async def update_password(
        self,
        user_id: UUID,
        new_password: str,
        *,
        commit: bool = True,
    ) -> Optional[User]:
        """
        Update user's password.
        
        Automatically hashes the new password.
        
        Args:
            user_id: User's UUID
            new_password: New plain text password
            commit: Whether to commit the transaction
            
        Returns:
            Updated User instance or None if not found
            
        Example:
            >>> user = await repo.update_password(
            ...     user_id,
            ...     "NewSecurePass123!"
            ... )
        """
        user = await self.get(user_id)
        if not user:
            return None
        
        # Hash new password
        hashed_password = hash_password(new_password)
        
        # Update password
        update_data = {"hashed_password": hashed_password}
        return await self.update(
            db_obj=user,
            obj_in=update_data,
            commit=commit
        )
    
    # ========================================================================
    # Statistics
    # ========================================================================
    
    async def get_user_statistics(self) -> dict:
        """
        Get user statistics.
        
        Returns:
            Dictionary with user counts and statistics
            
        Example:
            >>> stats = await repo.get_user_statistics()
            >>> print(f"Total users: {stats['total']}")
            >>> print(f"Active users: {stats['active']}")
        """
        total = await self.count()
        active = await self.count(is_active=True)
        inactive = await self.count(is_active=False)
        superusers = await self.count(is_superuser=True, is_active=True)
        
        return {
            "total": total,
            "active": active,
            "inactive": inactive,
            "superusers": superusers,
            "regular_users": active - superusers,
        }
