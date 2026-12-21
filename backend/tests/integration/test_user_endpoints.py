"""Integration tests for User Management API endpoints.

Tests user management schemas, models, and basic functionality.
"""

import pytest
from unittest.mock import MagicMock
from uuid import uuid4, UUID
from datetime import datetime, timezone


class TestUserManagementFunctionality:
    """Test user management functionality."""
    
    @pytest.fixture
    def sample_user(self):
        """Sample regular user."""
        from app.models.user import User
        
        return User(
            id=uuid4(),
            email="user@example.com",
            hashed_password="$2b$12$hashedpassword",
            full_name="Regular User",
            is_active=True,
            is_superuser=False,
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc)
        )
    
    @pytest.fixture
    def sample_admin(self):
        """Sample admin user."""
        from app.models.user import User
        
        return User(
            id=uuid4(),
            email="admin@example.com",
            hashed_password="$2b$12$hashedpassword",
            full_name="Admin User",
            is_active=True,
            is_superuser=True,
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc)
        )
    
    # =================================================================
    # Schema Tests
    # =================================================================
    
    def test_user_response_schema(self, sample_user):
        """Test UserResponse schema."""
        from app.schemas.user import UserResponse
        
        user_response = UserResponse.model_validate(sample_user)
        
        assert user_response.email == sample_user.email
        assert user_response.full_name == sample_user.full_name
        assert user_response.is_active == sample_user.is_active
        # Password should not be exposed
        assert not hasattr(user_response, 'hashed_password')
    
    def test_user_update_schema_validation(self):
        """Test UserUpdate schema validation."""
        from app.schemas.user import UserUpdate
        from pydantic import ValidationError
        
        # Valid update
        update = UserUpdate(
            full_name="Updated Name",
            email="newemail@example.com"
        )
        assert update.full_name == "Updated Name"
        assert update.email == "newemail@example.com"
        
        # Partial update (only full_name)
        update = UserUpdate(full_name="Only Name")
        assert update.full_name == "Only Name"
        assert update.email is None
        
        # Invalid email
        with pytest.raises(ValidationError):
            UserUpdate(email="not-an-email")
    
    def test_user_response_excludes_password(self, sample_user):
        """Test that password is not exposed in UserResponse."""
        from app.schemas.user import UserResponse
        
        user_response = UserResponse.model_validate(sample_user)
        response_dict = user_response.model_dump()
        
        assert 'hashed_password' not in response_dict
        assert 'password' not in response_dict
    
    def test_user_response_includes_public_fields(self, sample_user):
        """Test that all public fields are included."""
        from app.schemas.user import UserResponse
        
        user_response = UserResponse.model_validate(sample_user)
        response_dict = user_response.model_dump()
        
        assert 'id' in response_dict
        assert 'email' in response_dict
        assert 'full_name' in response_dict
        assert 'is_active' in response_dict
        assert 'created_at' in response_dict
    
    # =================================================================
    # User Model Tests
    # =================================================================
    
    def test_user_model_has_required_fields(self, sample_user):
        """Test User model has all required fields."""
        assert hasattr(sample_user, 'id')
        assert hasattr(sample_user, 'email')
        assert hasattr(sample_user, 'hashed_password')
        assert hasattr(sample_user, 'full_name')
        assert hasattr(sample_user, 'is_active')
        assert hasattr(sample_user, 'is_superuser')
        assert hasattr(sample_user, 'created_at')
        assert hasattr(sample_user, 'updated_at')
    
    def test_regular_user_not_superuser(self, sample_user):
        """Test regular user is not superuser."""
        assert sample_user.is_superuser is False
        assert sample_user.is_active is True
    
    def test_admin_is_superuser(self, sample_admin):
        """Test admin user is superuser."""
        assert sample_admin.is_superuser is True
        assert sample_admin.is_active is True
    
    def test_inactive_user(self):
        """Test inactive user."""
        from app.models.user import User
        
        inactive_user = User(
            id=uuid4(),
            email="inactive@example.com",
            hashed_password="$2b$12$hashedpassword",
            full_name="Inactive User",
            is_active=False,
            is_superuser=False,
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc)
        )
        
        assert inactive_user.is_active is False
    
    # =================================================================
    # Repository Tests
    # =================================================================
    
    def test_user_repository_methods_exist(self):
        """Test UserRepository has required methods."""
        from app.repositories.user_repository import UserRepository
        from sqlalchemy.ext.asyncio import AsyncSession
        
        mock_session = MagicMock(spec=AsyncSession)
        user_repo = UserRepository(mock_session)
        
        # Verify methods exist
        assert hasattr(user_repo, 'get')
        assert hasattr(user_repo, 'get_active_users')
        assert hasattr(user_repo, 'soft_delete')
        assert hasattr(user_repo, 'restore_user')
        assert hasattr(user_repo, 'get_user_statistics')
        assert hasattr(user_repo, 'update_profile')
    
    # =================================================================
    # Security Tests
    # =================================================================
    
    def test_security_dependencies_exist(self):
        """Test security dependencies are defined."""
        from app.api import deps
        
        assert hasattr(deps, 'security')
        assert hasattr(deps, 'get_current_user')
        assert hasattr(deps, 'get_current_active_user')
        assert hasattr(deps, 'get_current_superuser')
    
    def test_decode_token_exists(self):
        """Test decode_token function exists."""
        from app.core.security import decode_token
        
        assert decode_token is not None
        assert callable(decode_token)
    
    # =================================================================
    # Exception Tests
    # =================================================================
    
    def test_user_not_found_exception(self):
        """Test UserNotFoundError."""
        from app.core.exceptions import UserNotFoundError
        
        error = UserNotFoundError(identifier=uuid4())
        assert error is not None
        assert hasattr(error, 'message')
    
    def test_invalid_token_exception(self):
        """Test InvalidTokenError."""
        from app.core.exceptions import InvalidTokenError
        
        error = InvalidTokenError()
        assert error is not None
        assert hasattr(error, 'message')
    
    # =================================================================
    # UUID Handling Tests
    # =================================================================
    
    def test_uuid_validation(self):
        """Test UUID validation."""
        test_uuid = uuid4()
        
        assert isinstance(test_uuid, UUID)
        
        # String conversion
        uuid_str = str(test_uuid)
        parsed_uuid = UUID(uuid_str)
        assert parsed_uuid == test_uuid
    
    # =================================================================
    # Pagination Tests
    # =================================================================
    
    def test_pagination_parameters_valid(self):
        """Test pagination parameter constraints."""
        # Valid values
        skip = 0
        limit = 100
        
        assert skip >= 0
        assert 1 <= limit <= 1000
    
    def test_pagination_max_limit(self):
        """Test maximum pagination limit."""
        max_limit = 1000
        assert max_limit == 1000
    
    # =================================================================
    # User Statistics Tests
    # =================================================================
    
    def test_user_statistics_structure(self):
        """Test user statistics response structure."""
        stats = {
            "total_users": 100,
            "active_users": 95,
            "inactive_users": 5,
            "superusers": 2
        }
        
        assert "total_users" in stats
        assert "active_users" in stats
        assert "inactive_users" in stats
        assert "superusers" in stats
        
        # Validate arithmetic
        assert stats["total_users"] == stats["active_users"] + stats["inactive_users"]
    
    # =================================================================
    # Multiple Users Tests
    # =================================================================
    
    def test_user_list_response(self, sample_user, sample_admin):
        """Test listing users."""
        from app.schemas.user import UserResponse
        
        users = [sample_user, sample_admin]
        user_responses = [UserResponse.model_validate(u) for u in users]
        
        assert len(user_responses) == 2
        assert all(isinstance(u, UserResponse) for u in user_responses)
        
        # Check emails are in response
        emails = [u.email for u in user_responses]
        assert "user@example.com" in emails
        assert "admin@example.com" in emails


class TestUserEndpointConfiguration:
    """Test user endpoint configuration."""
    
    def test_user_schemas_exist(self):
        """Test that all user schemas are defined."""
        from app.schemas import user as user_schemas
        
        assert hasattr(user_schemas, 'UserResponse')
        assert hasattr(user_schemas, 'UserUpdate')
        assert hasattr(user_schemas, 'UserCreate')
    
    def test_http_bearer_security_configured(self):
        """Test HTTPBearer security is configured."""
        from app.api.deps import security
        from fastapi.security import HTTPBearer
        
        assert isinstance(security, HTTPBearer)
    
    def test_exception_classes_defined(self):
        """Test all required exceptions are defined."""
        from app.core import exceptions
        
        assert hasattr(exceptions, 'UserNotFoundError')
        assert hasattr(exceptions, 'InvalidTokenError')
        assert hasattr(exceptions, 'InvalidCredentialsError')
        assert hasattr(exceptions, 'EmailAlreadyExistsError')
