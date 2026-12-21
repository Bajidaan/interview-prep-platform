"""Base repository pattern for async CRUD operations.

This module provides a generic base repository class that can be extended
for specific models. It includes:
- CRUD operations (Create, Read, Update, Delete)
- Pagination support
- Query filtering
- Transaction handling
- Type safety with generics
"""

from typing import Any, Generic, Optional, Type, TypeVar, Union

from pydantic import BaseModel
from sqlalchemy import Select, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.base import Base

# Type variables for generic repository
ModelType = TypeVar("ModelType", bound=Base)
CreateSchemaType = TypeVar("CreateSchemaType", bound=BaseModel)
UpdateSchemaType = TypeVar("UpdateSchemaType", bound=BaseModel)


class BaseRepository(Generic[ModelType, CreateSchemaType, UpdateSchemaType]):
    """
    Base repository with async CRUD operations.
    
    Generic Parameters:
        ModelType: SQLAlchemy model class
        CreateSchemaType: Pydantic schema for creation
        UpdateSchemaType: Pydantic schema for updates
        
    Example:
        >>> class UserRepository(BaseRepository[User, UserCreate, UserUpdate]):
        ...     def __init__(self, session: AsyncSession):
        ...         super().__init__(User, session)
    """
    
    def __init__(self, model: Type[ModelType], session: AsyncSession):
        """
        Initialize repository.
        
        Args:
            model: SQLAlchemy model class
            session: Async database session
        """
        self.model = model
        self.session = session
    
    # ========================================================================
    # CREATE Operations
    # ========================================================================
    
    async def create(
        self,
        obj_in: Union[CreateSchemaType, dict[str, Any]],
        *,
        commit: bool = True,
        refresh: bool = True,
    ) -> ModelType:
        """
        Create a new record.
        
        Args:
            obj_in: Pydantic schema or dictionary with creation data
            commit: Whether to commit the transaction
            refresh: Whether to refresh the object after creation
            
        Returns:
            Created model instance
            
        Example:
            >>> user_data = UserCreate(email="test@example.com", ...)
            >>> user = await repo.create(user_data)
        """
        # Convert Pydantic model to dict if needed
        if isinstance(obj_in, dict):
            create_data = obj_in
        else:
            create_data = obj_in.model_dump(exclude_unset=True)
        
        # Create model instance
        db_obj = self.model(**create_data)
        
        # Add to session
        self.session.add(db_obj)
        
        # Commit if requested
        if commit:
            await self.session.commit()
        else:
            await self.session.flush()
        
        # Refresh to get generated fields
        if refresh:
            await self.session.refresh(db_obj)
        
        return db_obj
    
    async def create_many(
        self,
        objs_in: list[Union[CreateSchemaType, dict[str, Any]]],
        *,
        commit: bool = True,
    ) -> list[ModelType]:
        """
        Create multiple records.
        
        Args:
            objs_in: List of Pydantic schemas or dictionaries
            commit: Whether to commit the transaction
            
        Returns:
            List of created model instances
            
        Example:
            >>> users_data = [UserCreate(...), UserCreate(...)]
            >>> users = await repo.create_many(users_data)
        """
        db_objs = []
        
        for obj_in in objs_in:
            # Convert to dict if needed
            if isinstance(obj_in, dict):
                create_data = obj_in
            else:
                create_data = obj_in.model_dump(exclude_unset=True)
            
            db_obj = self.model(**create_data)
            db_objs.append(db_obj)
        
        # Add all to session
        self.session.add_all(db_objs)
        
        # Commit if requested
        if commit:
            await self.session.commit()
        else:
            await self.session.flush()
        
        return db_objs
    
    # ========================================================================
    # READ Operations
    # ========================================================================
    
    async def get(self, id: Any) -> Optional[ModelType]:
        """
        Get a single record by ID.
        
        Args:
            id: Primary key value
            
        Returns:
            Model instance or None if not found
            
        Example:
            >>> user = await repo.get(user_id)
            >>> if user:
            ...     print(user.email)
        """
        return await self.session.get(self.model, id)
    
    async def get_or_404(self, id: Any) -> ModelType:
        """
        Get a single record by ID or raise exception.
        
        Args:
            id: Primary key value
            
        Returns:
            Model instance
            
        Raises:
            NotFoundError: If record not found
            
        Example:
            >>> user = await repo.get_or_404(user_id)
        """
        from app.core.exceptions import NotFoundError
        
        obj = await self.get(id)
        if not obj:
            raise NotFoundError(
                resource_type=self.model.__name__,
                identifier=id
            )
        return obj
    
    async def get_by(
        self,
        **filters: Any
    ) -> Optional[ModelType]:
        """
        Get a single record by filters.
        
        Args:
            **filters: Field filters (e.g., email="test@example.com")
            
        Returns:
            Model instance or None if not found
            
        Example:
            >>> user = await repo.get_by(email="test@example.com")
        """
        query = select(self.model)
        
        # Apply filters
        for field, value in filters.items():
            query = query.where(getattr(self.model, field) == value)
        
        result = await self.session.execute(query)
        return result.scalar_one_or_none()
    
    async def get_multi(
        self,
        *,
        skip: int = 0,
        limit: int = 100,
        **filters: Any
    ) -> list[ModelType]:
        """
        Get multiple records with pagination.
        
        Args:
            skip: Number of records to skip (offset)
            limit: Maximum number of records to return
            **filters: Field filters
            
        Returns:
            List of model instances
            
        Example:
            >>> users = await repo.get_multi(skip=0, limit=10)
            >>> active_users = await repo.get_multi(is_active=True)
        """
        query = select(self.model)
        
        # Apply filters
        for field, value in filters.items():
            query = query.where(getattr(self.model, field) == value)
        
        # Apply pagination
        query = query.offset(skip).limit(limit)
        
        result = await self.session.execute(query)
        return list(result.scalars().all())
    
    async def get_all(self, **filters: Any) -> list[ModelType]:
        """
        Get all records (no pagination).
        
        Args:
            **filters: Field filters
            
        Returns:
            List of all matching model instances
            
        Warning:
            Use with caution on large tables. Consider using get_multi() instead.
            
        Example:
            >>> all_users = await repo.get_all()
            >>> active_users = await repo.get_all(is_active=True)
        """
        query = select(self.model)
        
        # Apply filters
        for field, value in filters.items():
            query = query.where(getattr(self.model, field) == value)
        
        result = await self.session.execute(query)
        return list(result.scalars().all())
    
    async def count(self, **filters: Any) -> int:
        """
        Count records.
        
        Args:
            **filters: Field filters
            
        Returns:
            Number of matching records
            
        Example:
            >>> total_users = await repo.count()
            >>> active_users = await repo.count(is_active=True)
        """
        query = select(func.count()).select_from(self.model)
        
        # Apply filters
        for field, value in filters.items():
            query = query.where(getattr(self.model, field) == value)
        
        result = await self.session.execute(query)
        return result.scalar() or 0
    
    async def exists(self, **filters: Any) -> bool:
        """
        Check if record exists.
        
        Args:
            **filters: Field filters
            
        Returns:
            True if at least one record exists, False otherwise
            
        Example:
            >>> exists = await repo.exists(email="test@example.com")
        """
        count = await self.count(**filters)
        return count > 0
    
    # ========================================================================
    # UPDATE Operations
    # ========================================================================
    
    async def update(
        self,
        *,
        db_obj: ModelType,
        obj_in: Union[UpdateSchemaType, dict[str, Any]],
        commit: bool = True,
        refresh: bool = True,
    ) -> ModelType:
        """
        Update a record.
        
        Args:
            db_obj: Existing model instance to update
            obj_in: Pydantic schema or dictionary with update data
            commit: Whether to commit the transaction
            refresh: Whether to refresh the object after update
            
        Returns:
            Updated model instance
            
        Example:
            >>> user = await repo.get(user_id)
            >>> update_data = UserUpdate(full_name="New Name")
            >>> user = await repo.update(db_obj=user, obj_in=update_data)
        """
        # Convert to dict if needed
        if isinstance(obj_in, dict):
            update_data = obj_in
        else:
            update_data = obj_in.model_dump(exclude_unset=True)
        
        # Update fields
        for field, value in update_data.items():
            setattr(db_obj, field, value)
        
        # Add to session (in case it's detached)
        self.session.add(db_obj)
        
        # Commit if requested
        if commit:
            await self.session.commit()
        else:
            await self.session.flush()
        
        # Refresh if requested
        if refresh:
            await self.session.refresh(db_obj)
        
        return db_obj
    
    async def update_by_id(
        self,
        id: Any,
        obj_in: Union[UpdateSchemaType, dict[str, Any]],
        *,
        commit: bool = True,
    ) -> Optional[ModelType]:
        """
        Update a record by ID.
        
        Args:
            id: Primary key value
            obj_in: Update data
            commit: Whether to commit the transaction
            
        Returns:
            Updated model instance or None if not found
            
        Example:
            >>> user = await repo.update_by_id(
            ...     user_id,
            ...     UserUpdate(full_name="New Name")
            ... )
        """
        db_obj = await self.get(id)
        if not db_obj:
            return None
        
        return await self.update(db_obj=db_obj, obj_in=obj_in, commit=commit)
    
    # ========================================================================
    # DELETE Operations
    # ========================================================================
    
    async def delete(
        self,
        *,
        db_obj: ModelType,
        commit: bool = True,
    ) -> ModelType:
        """
        Delete a record.
        
        Args:
            db_obj: Model instance to delete
            commit: Whether to commit the transaction
            
        Returns:
            Deleted model instance
            
        Example:
            >>> user = await repo.get(user_id)
            >>> await repo.delete(db_obj=user)
        """
        await self.session.delete(db_obj)
        
        if commit:
            await self.session.commit()
        else:
            await self.session.flush()
        
        return db_obj
    
    async def delete_by_id(
        self,
        id: Any,
        *,
        commit: bool = True,
    ) -> Optional[ModelType]:
        """
        Delete a record by ID.
        
        Args:
            id: Primary key value
            commit: Whether to commit the transaction
            
        Returns:
            Deleted model instance or None if not found
            
        Example:
            >>> deleted_user = await repo.delete_by_id(user_id)
        """
        db_obj = await self.get(id)
        if not db_obj:
            return None
        
        return await self.delete(db_obj=db_obj, commit=commit)
    
    async def delete_many(
        self,
        ids: list[Any],
        *,
        commit: bool = True,
    ) -> int:
        """
        Delete multiple records by IDs.
        
        Args:
            ids: List of primary key values
            commit: Whether to commit the transaction
            
        Returns:
            Number of deleted records
            
        Example:
            >>> deleted_count = await repo.delete_many([id1, id2, id3])
        """
        count = 0
        
        for id in ids:
            db_obj = await self.get(id)
            if db_obj:
                await self.session.delete(db_obj)
                count += 1
        
        if commit:
            await self.session.commit()
        else:
            await self.session.flush()
        
        return count
    
    # ========================================================================
    # Advanced Query Operations
    # ========================================================================
    
    def _build_query(self, **filters: Any) -> Select:
        """
        Build a base query with filters.
        
        Args:
            **filters: Field filters
            
        Returns:
            SQLAlchemy Select statement
            
        Note:
            This is a protected method for internal use and extension.
        """
        query = select(self.model)
        
        for field, value in filters.items():
            query = query.where(getattr(self.model, field) == value)
        
        return query
    
    async def paginate(
        self,
        *,
        page: int = 1,
        page_size: int = 10,
        **filters: Any
    ) -> dict[str, Any]:
        """
        Get paginated results with metadata.
        
        Args:
            page: Page number (1-indexed)
            page_size: Number of items per page
            **filters: Field filters
            
        Returns:
            Dictionary with items, total, page, page_size, total_pages
            
        Example:
            >>> result = await repo.paginate(page=1, page_size=10)
            >>> print(f"Page {result['page']} of {result['total_pages']}")
            >>> for item in result['items']:
            ...     print(item)
        """
        # Validate pagination parameters
        if page < 1:
            page = 1
        if page_size < 1:
            page_size = 10
        if page_size > 100:
            page_size = 100  # Max page size
        
        # Calculate offset
        skip = (page - 1) * page_size
        
        # Get total count
        total = await self.count(**filters)
        
        # Get items
        items = await self.get_multi(skip=skip, limit=page_size, **filters)
        
        # Calculate total pages
        total_pages = (total + page_size - 1) // page_size if total > 0 else 0
        
        return {
            "items": items,
            "total": total,
            "page": page,
            "page_size": page_size,
            "total_pages": total_pages,
            "has_next": page < total_pages,
            "has_prev": page > 1,
        }
    
    # ========================================================================
    # Transaction Support
    # ========================================================================
    
    async def commit(self) -> None:
        """
        Commit the current transaction.
        
        Example:
            >>> user = await repo.create(user_data, commit=False)
            >>> subscription = await sub_repo.create(sub_data, commit=False)
            >>> await repo.commit()  # Commit both
        """
        await self.session.commit()
    
    async def rollback(self) -> None:
        """
        Rollback the current transaction.
        
        Example:
            >>> try:
            ...     user = await repo.create(user_data, commit=False)
            ...     # Some operation that fails
            ...     await repo.commit()
            ... except Exception:
            ...     await repo.rollback()
        """
        await self.session.rollback()
    
    async def flush(self) -> None:
        """
        Flush pending changes to database.
        
        Useful for getting generated IDs without committing.
        
        Example:
            >>> user = await repo.create(user_data, commit=False)
            >>> await repo.flush()
            >>> user_id = user.id  # ID is now available
        """
        await self.session.flush()
    
    async def refresh(self, db_obj: ModelType) -> ModelType:
        """
        Refresh object from database.
        
        Args:
            db_obj: Model instance to refresh
            
        Returns:
            Refreshed model instance
            
        Example:
            >>> user = await repo.get(user_id)
            >>> # ... some other process updates the user ...
            >>> user = await repo.refresh(user)
        """
        await self.session.refresh(db_obj)
        return db_obj
