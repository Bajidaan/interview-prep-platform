"""Unit tests for base repository pattern."""

from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import pytest
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundError
from app.models import User
from app.repositories.base import BaseRepository


# ============================================================================
# Test Schemas
# ============================================================================

class UserCreate(BaseModel):
    """Test schema for user creation."""
    email: str
    full_name: str
    hashed_password: str


class UserUpdate(BaseModel):
    """Test schema for user updates."""
    full_name: str | None = None
    is_active: bool | None = None


# ============================================================================
# Test Repository
# ============================================================================

class UserRepository(BaseRepository[User, UserCreate, UserUpdate]):
    """Test repository for User model."""
    
    def __init__(self, session: AsyncSession):
        super().__init__(User, session)


# ============================================================================
# Fixtures
# ============================================================================

@pytest.fixture
def mock_session():
    """Create a mock async session."""
    session = AsyncMock(spec=AsyncSession)
    return session


@pytest.fixture
def user_repo(mock_session):
    """Create a user repository with mock session."""
    return UserRepository(mock_session)


@pytest.fixture
def sample_user():
    """Create a sample user instance."""
    user = User(
        id=uuid4(),
        email="test@example.com",
        hashed_password="hashed_password",
        full_name="Test User",
        is_active=True,
        is_superuser=False,
    )
    return user


# ============================================================================
# CREATE Operation Tests
# ============================================================================

class TestCreate:
    """Test create operations."""

    @pytest.mark.asyncio
    async def test_create_with_schema(self, user_repo, mock_session):
        """Test creating a record with Pydantic schema."""
        user_data = UserCreate(
            email="test@example.com",
            full_name="Test User",
            hashed_password="hashed"
        )
        
        # Mock session methods
        mock_session.commit = AsyncMock()
        mock_session.flush = AsyncMock()
        mock_session.refresh = AsyncMock()
        
        result = await user_repo.create(user_data)
        
        # Verify session methods were called
        mock_session.add.assert_called_once()
        mock_session.commit.assert_called_once()
        mock_session.refresh.assert_called_once()

    @pytest.mark.asyncio
    async def test_create_with_dict(self, user_repo, mock_session):
        """Test creating a record with dictionary."""
        user_data = {
            "email": "test@example.com",
            "full_name": "Test User",
            "hashed_password": "hashed"
        }
        
        mock_session.commit = AsyncMock()
        mock_session.flush = AsyncMock()
        mock_session.refresh = AsyncMock()
        
        result = await user_repo.create(user_data)
        
        mock_session.add.assert_called_once()
        mock_session.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_create_without_commit(self, user_repo, mock_session):
        """Test creating without committing."""
        user_data = UserCreate(
            email="test@example.com",
            full_name="Test User",
            hashed_password="hashed"
        )
        
        mock_session.flush = AsyncMock()
        mock_session.refresh = AsyncMock()
        
        result = await user_repo.create(user_data, commit=False)
        
        mock_session.add.assert_called_once()
        mock_session.flush.assert_called_once()
        # Commit should not be called
        mock_session.commit.assert_not_called()

    @pytest.mark.asyncio
    async def test_create_without_refresh(self, user_repo, mock_session):
        """Test creating without refreshing."""
        user_data = UserCreate(
            email="test@example.com",
            full_name="Test User",
            hashed_password="hashed"
        )
        
        mock_session.commit = AsyncMock()
        
        result = await user_repo.create(user_data, refresh=False)
        
        mock_session.add.assert_called_once()
        mock_session.commit.assert_called_once()
        # Refresh should not be called
        mock_session.refresh.assert_not_called()

    @pytest.mark.asyncio
    async def test_create_many(self, user_repo, mock_session):
        """Test creating multiple records."""
        users_data = [
            UserCreate(email=f"user{i}@example.com", full_name=f"User {i}", hashed_password="hashed")
            for i in range(3)
        ]
        
        mock_session.commit = AsyncMock()
        
        results = await user_repo.create_many(users_data)
        
        mock_session.add_all.assert_called_once()
        mock_session.commit.assert_called_once()
        
        # Verify add_all was called with list of 3 items
        call_args = mock_session.add_all.call_args[0][0]
        assert len(call_args) == 3


# ============================================================================
# READ Operation Tests
# ============================================================================

class TestRead:
    """Test read operations."""

    @pytest.mark.asyncio
    async def test_get_by_id(self, user_repo, mock_session, sample_user):
        """Test getting a record by ID."""
        mock_session.get = AsyncMock(return_value=sample_user)
        
        result = await user_repo.get(sample_user.id)
        
        assert result == sample_user
        mock_session.get.assert_called_once_with(User, sample_user.id)

    @pytest.mark.asyncio
    async def test_get_by_id_not_found(self, user_repo, mock_session):
        """Test getting a non-existent record."""
        mock_session.get = AsyncMock(return_value=None)
        
        result = await user_repo.get(uuid4())
        
        assert result is None

    @pytest.mark.asyncio
    async def test_get_or_404_found(self, user_repo, mock_session, sample_user):
        """Test get_or_404 when record exists."""
        mock_session.get = AsyncMock(return_value=sample_user)
        
        result = await user_repo.get_or_404(sample_user.id)
        
        assert result == sample_user

    @pytest.mark.asyncio
    async def test_get_or_404_not_found(self, user_repo, mock_session):
        """Test get_or_404 when record doesn't exist."""
        mock_session.get = AsyncMock(return_value=None)
        
        with pytest.raises(NotFoundError) as exc_info:
            await user_repo.get_or_404(uuid4())
        
        assert "User" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_get_by_filters(self, user_repo, mock_session, sample_user):
        """Test getting a record by filters."""
        # Mock execute result
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = sample_user
        mock_session.execute = AsyncMock(return_value=mock_result)
        
        result = await user_repo.get_by(email="test@example.com")
        
        assert result == sample_user
        mock_session.execute.assert_called_once()

    @pytest.mark.asyncio
    async def test_get_multi(self, user_repo, mock_session):
        """Test getting multiple records."""
        users = [
            User(id=uuid4(), email=f"user{i}@example.com", hashed_password="hashed", full_name=f"User {i}")
            for i in range(5)
        ]
        
        # Mock execute result
        mock_scalars = MagicMock()
        mock_scalars.all.return_value = users
        mock_result = MagicMock()
        mock_result.scalars.return_value = mock_scalars
        mock_session.execute = AsyncMock(return_value=mock_result)
        
        results = await user_repo.get_multi(skip=0, limit=10)
        
        assert len(results) == 5
        mock_session.execute.assert_called_once()

    @pytest.mark.asyncio
    async def test_get_multi_with_filters(self, user_repo, mock_session):
        """Test getting multiple records with filters."""
        mock_scalars = MagicMock()
        mock_scalars.all.return_value = []
        mock_result = MagicMock()
        mock_result.scalars.return_value = mock_scalars
        mock_session.execute = AsyncMock(return_value=mock_result)
        
        results = await user_repo.get_multi(is_active=True)
        
        mock_session.execute.assert_called_once()

    @pytest.mark.asyncio
    async def test_get_all(self, user_repo, mock_session):
        """Test getting all records."""
        users = [
            User(id=uuid4(), email=f"user{i}@example.com", hashed_password="hashed", full_name=f"User {i}")
            for i in range(3)
        ]
        
        mock_scalars = MagicMock()
        mock_scalars.all.return_value = users
        mock_result = MagicMock()
        mock_result.scalars.return_value = mock_scalars
        mock_session.execute = AsyncMock(return_value=mock_result)
        
        results = await user_repo.get_all()
        
        assert len(results) == 3

    @pytest.mark.asyncio
    async def test_count(self, user_repo, mock_session):
        """Test counting records."""
        mock_result = MagicMock()
        mock_result.scalar.return_value = 42
        mock_session.execute = AsyncMock(return_value=mock_result)
        
        count = await user_repo.count()
        
        assert count == 42

    @pytest.mark.asyncio
    async def test_count_with_filters(self, user_repo, mock_session):
        """Test counting with filters."""
        mock_result = MagicMock()
        mock_result.scalar.return_value = 10
        mock_session.execute = AsyncMock(return_value=mock_result)
        
        count = await user_repo.count(is_active=True)
        
        assert count == 10

    @pytest.mark.asyncio
    async def test_exists_true(self, user_repo, mock_session):
        """Test exists when record exists."""
        mock_result = MagicMock()
        mock_result.scalar.return_value = 1
        mock_session.execute = AsyncMock(return_value=mock_result)
        
        exists = await user_repo.exists(email="test@example.com")
        
        assert exists is True

    @pytest.mark.asyncio
    async def test_exists_false(self, user_repo, mock_session):
        """Test exists when record doesn't exist."""
        mock_result = MagicMock()
        mock_result.scalar.return_value = 0
        mock_session.execute = AsyncMock(return_value=mock_result)
        
        exists = await user_repo.exists(email="nonexistent@example.com")
        
        assert exists is False


# ============================================================================
# UPDATE Operation Tests
# ============================================================================

class TestUpdate:
    """Test update operations."""

    @pytest.mark.asyncio
    async def test_update_with_schema(self, user_repo, mock_session, sample_user):
        """Test updating with Pydantic schema."""
        update_data = UserUpdate(full_name="Updated Name")
        
        mock_session.commit = AsyncMock()
        mock_session.flush = AsyncMock()
        mock_session.refresh = AsyncMock()
        
        result = await user_repo.update(db_obj=sample_user, obj_in=update_data)
        
        assert sample_user.full_name == "Updated Name"
        mock_session.add.assert_called_once_with(sample_user)
        mock_session.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_update_with_dict(self, user_repo, mock_session, sample_user):
        """Test updating with dictionary."""
        update_data = {"full_name": "Updated Name"}
        
        mock_session.commit = AsyncMock()
        mock_session.refresh = AsyncMock()
        
        result = await user_repo.update(db_obj=sample_user, obj_in=update_data)
        
        assert sample_user.full_name == "Updated Name"

    @pytest.mark.asyncio
    async def test_update_without_commit(self, user_repo, mock_session, sample_user):
        """Test updating without committing."""
        update_data = UserUpdate(full_name="Updated Name")
        
        mock_session.flush = AsyncMock()
        mock_session.refresh = AsyncMock()
        
        result = await user_repo.update(db_obj=sample_user, obj_in=update_data, commit=False)
        
        mock_session.flush.assert_called_once()
        mock_session.commit.assert_not_called()

    @pytest.mark.asyncio
    async def test_update_by_id_found(self, user_repo, mock_session, sample_user):
        """Test updating by ID when record exists."""
        mock_session.get = AsyncMock(return_value=sample_user)
        mock_session.commit = AsyncMock()
        mock_session.refresh = AsyncMock()
        
        update_data = UserUpdate(full_name="Updated Name")
        result = await user_repo.update_by_id(sample_user.id, update_data)
        
        assert result is not None
        assert result.full_name == "Updated Name"

    @pytest.mark.asyncio
    async def test_update_by_id_not_found(self, user_repo, mock_session):
        """Test updating by ID when record doesn't exist."""
        mock_session.get = AsyncMock(return_value=None)
        
        update_data = UserUpdate(full_name="Updated Name")
        result = await user_repo.update_by_id(uuid4(), update_data)
        
        assert result is None


# ============================================================================
# DELETE Operation Tests
# ============================================================================

class TestDelete:
    """Test delete operations."""

    @pytest.mark.asyncio
    async def test_delete(self, user_repo, mock_session, sample_user):
        """Test deleting a record."""
        mock_session.delete = AsyncMock()
        mock_session.commit = AsyncMock()
        
        result = await user_repo.delete(db_obj=sample_user)
        
        assert result == sample_user
        mock_session.delete.assert_called_once_with(sample_user)
        mock_session.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_delete_without_commit(self, user_repo, mock_session, sample_user):
        """Test deleting without committing."""
        mock_session.delete = AsyncMock()
        mock_session.flush = AsyncMock()
        
        result = await user_repo.delete(db_obj=sample_user, commit=False)
        
        mock_session.delete.assert_called_once()
        mock_session.flush.assert_called_once()
        mock_session.commit.assert_not_called()

    @pytest.mark.asyncio
    async def test_delete_by_id_found(self, user_repo, mock_session, sample_user):
        """Test deleting by ID when record exists."""
        mock_session.get = AsyncMock(return_value=sample_user)
        mock_session.delete = AsyncMock()
        mock_session.commit = AsyncMock()
        
        result = await user_repo.delete_by_id(sample_user.id)
        
        assert result == sample_user
        mock_session.delete.assert_called_once()

    @pytest.mark.asyncio
    async def test_delete_by_id_not_found(self, user_repo, mock_session):
        """Test deleting by ID when record doesn't exist."""
        mock_session.get = AsyncMock(return_value=None)
        
        result = await user_repo.delete_by_id(uuid4())
        
        assert result is None
        mock_session.delete.assert_not_called()

    @pytest.mark.asyncio
    async def test_delete_many(self, user_repo, mock_session):
        """Test deleting multiple records."""
        users = [
            User(id=uuid4(), email=f"user{i}@example.com", hashed_password="hashed", full_name=f"User {i}")
            for i in range(3)
        ]
        
        # Mock get to return users
        mock_session.get = AsyncMock(side_effect=users)
        mock_session.delete = AsyncMock()
        mock_session.commit = AsyncMock()
        
        ids = [user.id for user in users]
        count = await user_repo.delete_many(ids)
        
        assert count == 3
        assert mock_session.delete.call_count == 3


# ============================================================================
# Pagination Tests
# ============================================================================

class TestPagination:
    """Test pagination functionality."""

    @pytest.mark.asyncio
    async def test_paginate_first_page(self, user_repo, mock_session):
        """Test pagination on first page."""
        users = [
            User(id=uuid4(), email=f"user{i}@example.com", hashed_password="hashed", full_name=f"User {i}")
            for i in range(10)
        ]
        
        # Mock count
        mock_count_result = MagicMock()
        mock_count_result.scalar.return_value = 25
        
        # Mock get_multi
        mock_items_scalars = MagicMock()
        mock_items_scalars.all.return_value = users
        mock_items_result = MagicMock()
        mock_items_result.scalars.return_value = mock_items_scalars
        
        mock_session.execute = AsyncMock(side_effect=[mock_count_result, mock_items_result])
        
        result = await user_repo.paginate(page=1, page_size=10)
        
        assert result["page"] == 1
        assert result["page_size"] == 10
        assert result["total"] == 25
        assert result["total_pages"] == 3
        assert result["has_next"] is True
        assert result["has_prev"] is False
        assert len(result["items"]) == 10

    @pytest.mark.asyncio
    async def test_paginate_middle_page(self, user_repo, mock_session):
        """Test pagination on middle page."""
        # Mock count
        mock_count_result = MagicMock()
        mock_count_result.scalar.return_value = 25
        
        # Mock get_multi
        mock_items_scalars = MagicMock()
        mock_items_scalars.all.return_value = []
        mock_items_result = MagicMock()
        mock_items_result.scalars.return_value = mock_items_scalars
        
        mock_session.execute = AsyncMock(side_effect=[mock_count_result, mock_items_result])
        
        result = await user_repo.paginate(page=2, page_size=10)
        
        assert result["page"] == 2
        assert result["has_next"] is True
        assert result["has_prev"] is True

    @pytest.mark.asyncio
    async def test_paginate_last_page(self, user_repo, mock_session):
        """Test pagination on last page."""
        # Mock count
        mock_count_result = MagicMock()
        mock_count_result.scalar.return_value = 25
        
        # Mock get_multi
        mock_items_scalars = MagicMock()
        mock_items_scalars.all.return_value = []
        mock_items_result = MagicMock()
        mock_items_result.scalars.return_value = mock_items_scalars
        
        mock_session.execute = AsyncMock(side_effect=[mock_count_result, mock_items_result])
        
        result = await user_repo.paginate(page=3, page_size=10)
        
        assert result["page"] == 3
        assert result["has_next"] is False
        assert result["has_prev"] is True

    @pytest.mark.asyncio
    async def test_paginate_invalid_page(self, user_repo, mock_session):
        """Test pagination with invalid page number."""
        # Mock count
        mock_count_result = MagicMock()
        mock_count_result.scalar.return_value = 10
        
        # Mock get_multi
        mock_items_scalars = MagicMock()
        mock_items_scalars.all.return_value = []
        mock_items_result = MagicMock()
        mock_items_result.scalars.return_value = mock_items_scalars
        
        mock_session.execute = AsyncMock(side_effect=[mock_count_result, mock_items_result])
        
        # Page 0 should be corrected to 1
        result = await user_repo.paginate(page=0, page_size=10)
        
        assert result["page"] == 1

    @pytest.mark.asyncio
    async def test_paginate_max_page_size(self, user_repo, mock_session):
        """Test pagination with page size exceeding maximum."""
        # Mock count
        mock_count_result = MagicMock()
        mock_count_result.scalar.return_value = 10
        
        # Mock get_multi
        mock_items_scalars = MagicMock()
        mock_items_scalars.all.return_value = []
        mock_items_result = MagicMock()
        mock_items_result.scalars.return_value = mock_items_scalars
        
        mock_session.execute = AsyncMock(side_effect=[mock_count_result, mock_items_result])
        
        # Page size 200 should be capped at 100
        result = await user_repo.paginate(page=1, page_size=200)
        
        assert result["page_size"] == 100

    @pytest.mark.asyncio
    async def test_paginate_empty_results(self, user_repo, mock_session):
        """Test pagination with no results."""
        # Mock count
        mock_count_result = MagicMock()
        mock_count_result.scalar.return_value = 0
        
        # Mock get_multi
        mock_items_scalars = MagicMock()
        mock_items_scalars.all.return_value = []
        mock_items_result = MagicMock()
        mock_items_result.scalars.return_value = mock_items_scalars
        
        mock_session.execute = AsyncMock(side_effect=[mock_count_result, mock_items_result])
        
        result = await user_repo.paginate(page=1, page_size=10)
        
        assert result["total"] == 0
        assert result["total_pages"] == 0
        assert len(result["items"]) == 0


# ============================================================================
# Transaction Tests
# ============================================================================

class TestTransactions:
    """Test transaction handling."""

    @pytest.mark.asyncio
    async def test_commit(self, user_repo, mock_session):
        """Test manual commit."""
        mock_session.commit = AsyncMock()
        
        await user_repo.commit()
        
        mock_session.commit.assert_called_once()

    @pytest.mark.asyncio
    async def test_rollback(self, user_repo, mock_session):
        """Test manual rollback."""
        mock_session.rollback = AsyncMock()
        
        await user_repo.rollback()
        
        mock_session.rollback.assert_called_once()

    @pytest.mark.asyncio
    async def test_flush(self, user_repo, mock_session):
        """Test manual flush."""
        mock_session.flush = AsyncMock()
        
        await user_repo.flush()
        
        mock_session.flush.assert_called_once()

    @pytest.mark.asyncio
    async def test_refresh(self, user_repo, mock_session, sample_user):
        """Test manual refresh."""
        mock_session.refresh = AsyncMock()
        
        result = await user_repo.refresh(sample_user)
        
        assert result == sample_user
        mock_session.refresh.assert_called_once_with(sample_user)
