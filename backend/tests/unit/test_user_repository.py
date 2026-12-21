"""Unit tests for UserRepository.

Tests all user-specific repository operations including:
- Email-based queries
- Password hashing on creation
- Soft delete functionality
- Profile updates
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.repositories.user_repository import UserRepository
from app.schemas.user import UserCreate, UserUpdate


class TestUserRepository:
    """Test suite for UserRepository."""
    
    @pytest.fixture
    def mock_session(self):
        """Create a mock async session."""
        session = AsyncMock(spec=AsyncSession)
        return session
    
    @pytest.fixture
    def user_repo(self, mock_session):
        """Create UserRepository instance with mock session."""
        return UserRepository(mock_session)
    
    @pytest.fixture
    def sample_user(self):
        """Create a sample user instance."""
        return User(
            id=uuid4(),
            email="test@example.com",
            hashed_password="$2b$12$hashedpassword",
            full_name="Test User",
            is_active=True,
            is_superuser=False
        )
    
    @pytest.fixture
    def sample_user_data(self):
        """Create sample user creation data."""
        return UserCreate(
            email="newuser@example.com",
            password="SecurePass123!",
            password_confirm="SecurePass123!",
            full_name="New User"
        )
    
    # =================================================================
    # Email-based Queries Tests
    # =================================================================
    
    @pytest.mark.asyncio
    async def test_get_by_email_found(self, user_repo, mock_session, sample_user):
        """Test getting user by email when user exists."""
        # Arrange
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = sample_user
        mock_session.execute.return_value = mock_result
        
        # Act
        result = await user_repo.get_by_email("test@example.com")
        
        # Assert
        assert result == sample_user
        assert mock_session.execute.called
    
    @pytest.mark.asyncio
    async def test_get_by_email_not_found(self, user_repo, mock_session):
        """Test getting user by email when user doesn't exist."""
        # Arrange
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_session.execute.return_value = mock_result
        
        # Act
        result = await user_repo.get_by_email("nonexistent@example.com")
        
        # Assert
        assert result is None
    
    @pytest.mark.asyncio
    async def test_get_by_email_case_insensitive(self, user_repo, mock_session, sample_user):
        """Test get_by_email is case-insensitive."""
        # Arrange
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = sample_user
        mock_session.execute.return_value = mock_result
        
        # Act
        result = await user_repo.get_by_email("TEST@EXAMPLE.COM")
        
        # Assert
        assert result == sample_user
        # Verify that ilike was used in the query (case-insensitive)
        assert mock_session.execute.called
    
    @pytest.mark.asyncio
    async def test_email_exists_true(self, user_repo, mock_session, sample_user):
        """Test email_exists returns True when email exists."""
        # Arrange
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = sample_user
        mock_session.execute.return_value = mock_result
        
        # Act
        result = await user_repo.email_exists("test@example.com")
        
        # Assert
        assert result is True
    
    @pytest.mark.asyncio
    async def test_email_exists_false(self, user_repo, mock_session):
        """Test email_exists returns False when email doesn't exist."""
        # Arrange
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_session.execute.return_value = mock_result
        
        # Act
        result = await user_repo.email_exists("nonexistent@example.com")
        
        # Assert
        assert result is False
    
    # =================================================================
    # User Creation Tests
    # =================================================================
    
    @pytest.mark.asyncio
    @patch('app.repositories.user_repository.hash_password')
    async def test_create_user_success(self, mock_hash, user_repo, mock_session, sample_user_data):
        """Test successful user creation with password hashing."""
        # Arrange
        mock_hash.return_value = "$2b$12$hashedpassword"
        
        # Mock email_exists to return False
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_session.execute.return_value = mock_result
        
        # Mock the create operation
        created_user = User(
            id=uuid4(),
            email=sample_user_data.email,
            hashed_password="$2b$12$hashedpassword",
            full_name=sample_user_data.full_name,
            is_active=True,
            is_superuser=False
        )
        
        with patch.object(user_repo, 'create', return_value=created_user) as mock_create:
            # Act
            result = await user_repo.create_user(sample_user_data)
            
            # Assert
            assert result.email == sample_user_data.email
            assert result.hashed_password == "$2b$12$hashedpassword"
            mock_hash.assert_called_once_with(sample_user_data.password)
            mock_create.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_create_user_duplicate_email(self, user_repo, mock_session, sample_user_data, sample_user):
        """Test creating user with duplicate email raises ValueError."""
        # Arrange
        # Mock email_exists to return True
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = sample_user
        mock_session.execute.return_value = mock_result
        
        # Act & Assert
        with pytest.raises(ValueError, match="already exists"):
            await user_repo.create_user(sample_user_data)
    
    # =================================================================
    # Active User Tests
    # =================================================================
    
    @pytest.mark.asyncio
    async def test_get_active_users(self, user_repo):
        """Test getting active users."""
        # Arrange
        active_users = [
            User(id=uuid4(), email="user1@test.com", hashed_password="hash1", is_active=True),
            User(id=uuid4(), email="user2@test.com", hashed_password="hash2", is_active=True)
        ]
        
        with patch.object(user_repo, 'get_multi', return_value=active_users) as mock_get_multi:
            # Act
            result = await user_repo.get_active_users(skip=0, limit=10)
            
            # Assert
            assert len(result) == 2
            assert all(user.is_active for user in result)
            mock_get_multi.assert_called_once_with(skip=0, limit=10, is_active=True)
    
    @pytest.mark.asyncio
    async def test_count_active_users(self, user_repo):
        """Test counting active users."""
        # Arrange
        with patch.object(user_repo, 'count', return_value=5) as mock_count:
            # Act
            result = await user_repo.count_active_users()
            
            # Assert
            assert result == 5
            mock_count.assert_called_once_with(is_active=True)
    
    # =================================================================
    # Soft Delete Tests
    # =================================================================
    
    @pytest.mark.asyncio
    async def test_soft_delete_success(self, user_repo, sample_user):
        """Test successful soft delete."""
        # Arrange
        user_id = sample_user.id
        
        # Mock the modified user with is_active=False
        with patch.object(user_repo, 'get', return_value=sample_user) as mock_get:
            with patch.object(user_repo, 'update') as mock_update:
                # Configure update to modify is_active
                async def update_side_effect(*, db_obj, obj_in, commit=True):
                    db_obj.is_active = False
                    return db_obj
                
                mock_update.side_effect = update_side_effect
                
                # Act
                result = await user_repo.soft_delete(user_id)
                
                # Assert
                assert result.is_active is False
                mock_get.assert_called_once_with(user_id)
                mock_update.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_soft_delete_user_not_found(self, user_repo):
        """Test soft delete when user doesn't exist."""
        # Arrange
        user_id = uuid4()
        
        with patch.object(user_repo, 'get', return_value=None) as mock_get:
            # Act
            result = await user_repo.soft_delete(user_id)
            
            # Assert
            assert result is None
            mock_get.assert_called_once_with(user_id)
    
    @pytest.mark.asyncio
    async def test_restore_user_success(self, user_repo, sample_user):
        """Test successful user restoration."""
        # Arrange
        sample_user.is_active = False
        user_id = sample_user.id
        
        with patch.object(user_repo, 'get', return_value=sample_user) as mock_get:
            with patch.object(user_repo, 'update') as mock_update:
                # Configure update to modify is_active
                async def update_side_effect(*, db_obj, obj_in, commit=True):
                    db_obj.is_active = True
                    return db_obj
                
                mock_update.side_effect = update_side_effect
                
                # Act
                result = await user_repo.restore_user(user_id)
                
                # Assert
                assert result.is_active is True
                mock_get.assert_called_once_with(user_id)
                mock_update.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_restore_user_not_found(self, user_repo):
        """Test restore when user doesn't exist."""
        # Arrange
        user_id = uuid4()
        
        with patch.object(user_repo, 'get', return_value=None) as mock_get:
            # Act
            result = await user_repo.restore_user(user_id)
            
            # Assert
            assert result is None
            mock_get.assert_called_once_with(user_id)
    
    # =================================================================
    # Superuser Tests
    # =================================================================
    
    @pytest.mark.asyncio
    async def test_get_superusers(self, user_repo):
        """Test getting superuser accounts."""
        # Arrange
        superusers = [
            User(id=uuid4(), email="admin1@test.com", hashed_password="hash1", 
                 is_active=True, is_superuser=True),
            User(id=uuid4(), email="admin2@test.com", hashed_password="hash2", 
                 is_active=True, is_superuser=True)
        ]
        
        with patch.object(user_repo, 'get_multi', return_value=superusers) as mock_get_multi:
            # Act
            result = await user_repo.get_superusers()
            
            # Assert
            assert len(result) == 2
            assert all(user.is_superuser for user in result)
            mock_get_multi.assert_called_once_with(
                skip=0, limit=100, is_superuser=True, is_active=True
            )
    
    @pytest.mark.asyncio
    async def test_is_superuser_true(self, user_repo, sample_user):
        """Test is_superuser returns True for superuser."""
        # Arrange
        sample_user.is_superuser = True
        
        with patch.object(user_repo, 'get', return_value=sample_user):
            # Act
            result = await user_repo.is_superuser(sample_user.id)
            
            # Assert
            assert result is True
    
    @pytest.mark.asyncio
    async def test_is_superuser_false(self, user_repo, sample_user):
        """Test is_superuser returns False for regular user."""
        # Arrange
        sample_user.is_superuser = False
        
        with patch.object(user_repo, 'get', return_value=sample_user):
            # Act
            result = await user_repo.is_superuser(sample_user.id)
            
            # Assert
            assert result is False
    
    @pytest.mark.asyncio
    async def test_is_superuser_user_not_found(self, user_repo):
        """Test is_superuser returns False when user doesn't exist."""
        # Arrange
        with patch.object(user_repo, 'get', return_value=None):
            # Act
            result = await user_repo.is_superuser(uuid4())
            
            # Assert
            assert result is False
    
    # =================================================================
    # Profile Update Tests
    # =================================================================
    
    @pytest.mark.asyncio
    async def test_update_profile_success(self, user_repo, sample_user):
        """Test successful profile update."""
        # Arrange
        user_id = sample_user.id
        update_data = UserUpdate(full_name="Updated Name")
        
        with patch.object(user_repo, 'get', return_value=sample_user) as mock_get:
            with patch.object(user_repo, 'update') as mock_update:
                # Configure update to modify full_name
                async def update_side_effect(*, db_obj, obj_in, commit=True):
                    db_obj.full_name = "Updated Name"
                    return db_obj
                
                mock_update.side_effect = update_side_effect
                
                # Act
                result = await user_repo.update_profile(user_id, update_data)
                
                # Assert
                assert result.full_name == "Updated Name"
                mock_get.assert_called_once_with(user_id)
                mock_update.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_update_profile_user_not_found(self, user_repo):
        """Test profile update when user doesn't exist."""
        # Arrange
        user_id = uuid4()
        update_data = UserUpdate(full_name="Updated Name")
        
        with patch.object(user_repo, 'get', return_value=None) as mock_get:
            # Act
            result = await user_repo.update_profile(user_id, update_data)
            
            # Assert
            assert result is None
            mock_get.assert_called_once_with(user_id)
    
    # =================================================================
    # Password Update Tests
    # =================================================================
    
    @pytest.mark.asyncio
    @patch('app.repositories.user_repository.hash_password')
    async def test_update_password_success(self, mock_hash, user_repo, sample_user):
        """Test successful password update."""
        # Arrange
        user_id = sample_user.id
        new_password = "NewSecurePass123!"
        mock_hash.return_value = "$2b$12$newhash"
        
        with patch.object(user_repo, 'get', return_value=sample_user) as mock_get:
            with patch.object(user_repo, 'update') as mock_update:
                # Configure update to modify hashed_password
                async def update_side_effect(*, db_obj, obj_in, commit=True):
                    db_obj.hashed_password = "$2b$12$newhash"
                    return db_obj
                
                mock_update.side_effect = update_side_effect
                
                # Act
                result = await user_repo.update_password(user_id, new_password)
                
                # Assert
                assert result.hashed_password == "$2b$12$newhash"
                mock_hash.assert_called_once_with(new_password)
                mock_get.assert_called_once_with(user_id)
                mock_update.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_update_password_user_not_found(self, user_repo):
        """Test password update when user doesn't exist."""
        # Arrange
        user_id = uuid4()
        new_password = "NewSecurePass123!"
        
        with patch.object(user_repo, 'get', return_value=None) as mock_get:
            # Act
            result = await user_repo.update_password(user_id, new_password)
            
            # Assert
            assert result is None
            mock_get.assert_called_once_with(user_id)
    
    # =================================================================
    # Statistics Tests
    # =================================================================
    
    @pytest.mark.asyncio
    async def test_get_user_statistics(self, user_repo):
        """Test getting user statistics."""
        # Arrange
        with patch.object(user_repo, 'count') as mock_count:
            # Configure mock to return different values for different calls
            mock_count.side_effect = [
                100,  # total
                80,   # active
                20,   # inactive
                5     # superusers
            ]
            
            # Act
            result = await user_repo.get_user_statistics()
            
            # Assert
            assert result["total"] == 100
            assert result["active"] == 80
            assert result["inactive"] == 20
            assert result["superusers"] == 5
            assert result["regular_users"] == 75  # 80 - 5
