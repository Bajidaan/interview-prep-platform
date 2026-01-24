"""Tests for custom exceptions."""

import pytest

from app.core.exceptions import (
    AlreadyExistsError,
    AuthenticationError,
    AuthorizationError,
    BusinessLogicError,
    ConfigurationError,
    ConflictError,
    DatabaseConnectionError,
    DatabaseError,
    DatabaseIntegrityError,
    DuplicateEmailError,
    EmailNotVerifiedError,
    EmailServiceError,
    ExternalServiceError,
    FeatureNotAvailableError,
    FileTooLargeError,
    FileUploadError,
    InactiveUserError,
    InsufficientPermissionsError,
    InterviewAlreadyCompletedError,
    InterviewError,
    InterviewNotFoundError,
    InterviewNotStartedError,
    InvalidCredentialsError,
    InvalidEmailError,
    InvalidFileTypeError,
    InvalidInputError,
    InvalidTokenError,
    LLMServiceError,
    MissingConfigError,
    NotFoundError,
    PaymentServiceError,
    QuestionNotFoundError,
    QuotaExceededError,
    RateLimitError,
    ResourceError,
    ResourceOwnershipError,
    StorageServiceError,
    SubscriptionError,
    TokenExpiredError,
    TokenTypeError,
    UserNotFoundError,
    ValidationError,
    WeakPasswordError,
)


class TestBaseExceptions:
    """Test base exception classes."""

    def test_authentication_error(self):
        """Test AuthenticationError."""
        error = AuthenticationError("Test auth error")
        
        assert str(error) == "Test auth error"
        assert error.status_code == 401
        assert isinstance(error.details, dict)

    def test_authorization_error(self):
        """Test AuthorizationError."""
        error = AuthorizationError("Test authz error")
        
        assert str(error) == "Test authz error"
        assert error.status_code == 403

    def test_validation_error(self):
        """Test ValidationError."""
        error = ValidationError("Invalid input", field="email")
        
        assert str(error) == "Invalid input"
        assert error.status_code == 422
        assert error.field == "email"


class TestAuthenticationExceptions:
    """Test authentication-related exceptions."""

    def test_invalid_credentials_error(self):
        """Test InvalidCredentialsError."""
        error = InvalidCredentialsError()
        
        assert "Invalid email or password" in str(error)
        assert error.status_code == 401

    def test_token_expired_error(self):
        """Test TokenExpiredError."""
        error = TokenExpiredError()
        
        assert "expired" in str(error).lower()
        assert error.status_code == 401

    def test_invalid_token_error(self):
        """Test InvalidTokenError."""
        error = InvalidTokenError()
        
        assert "invalid" in str(error).lower()
        assert error.status_code == 401

    def test_token_type_error(self):
        """Test TokenTypeError."""
        error = TokenTypeError(expected="access", received="refresh")
        
        assert "access" in str(error)
        assert "refresh" in str(error)
        assert error.status_code == 401

    def test_inactive_user_error(self):
        """Test InactiveUserError."""
        error = InactiveUserError()
        
        assert "inactive" in str(error).lower()
        assert error.status_code == 401

    def test_email_not_verified_error(self):
        """Test EmailNotVerifiedError."""
        error = EmailNotVerifiedError()
        
        assert "not verified" in str(error).lower()
        assert error.status_code == 401


class TestAuthorizationExceptions:
    """Test authorization-related exceptions."""

    def test_insufficient_permissions_error(self):
        """Test InsufficientPermissionsError."""
        error = InsufficientPermissionsError(required_permission="admin")
        
        assert "admin" in str(error)
        assert error.status_code == 403

    def test_resource_ownership_error(self):
        """Test ResourceOwnershipError."""
        error = ResourceOwnershipError(resource_type="interview")
        
        assert "interview" in str(error)
        assert error.status_code == 403


class TestValidationExceptions:
    """Test validation-related exceptions."""

    def test_weak_password_error(self):
        """Test WeakPasswordError."""
        errors = ["Too short", "No uppercase"]
        error = WeakPasswordError(errors=errors)
        
        assert "security requirements" in str(error)
        assert error.field == "password"
        assert error.details["errors"] == errors
        assert error.status_code == 422

    def test_invalid_email_error(self):
        """Test InvalidEmailError."""
        email = "invalid-email"
        error = InvalidEmailError(email=email)
        
        assert email in str(error)
        assert error.field == "email"
        assert error.status_code == 422

    def test_duplicate_email_error(self):
        """Test DuplicateEmailError."""
        email = "test@example.com"
        error = DuplicateEmailError(email=email)
        
        assert email in str(error)
        assert "already registered" in str(error)
        assert error.field == "email"
        assert error.status_code == 422

    def test_invalid_input_error(self):
        """Test InvalidInputError."""
        error = InvalidInputError(field="age", message="Must be positive")
        
        assert "Must be positive" in str(error)
        assert error.field == "age"
        assert error.status_code == 422


class TestResourceExceptions:
    """Test resource-related exceptions."""

    def test_not_found_error(self):
        """Test NotFoundError."""
        error = NotFoundError(resource_type="User", identifier="123")
        
        assert "User" in str(error)
        assert "123" in str(error)
        assert error.status_code == 404
        assert error.resource_type == "User"
        assert error.identifier == "123"

    def test_user_not_found_error(self):
        """Test UserNotFoundError."""
        error = UserNotFoundError(identifier="user123")
        
        assert "User" in str(error)
        assert "user123" in str(error)
        assert error.status_code == 404

    def test_interview_not_found_error(self):
        """Test InterviewNotFoundError."""
        error = InterviewNotFoundError(identifier="interview123")
        
        assert "Interview" in str(error)
        assert "interview123" in str(error)
        assert error.status_code == 404

    def test_question_not_found_error(self):
        """Test QuestionNotFoundError."""
        error = QuestionNotFoundError(identifier="question123")
        
        assert "Question" in str(error)
        assert "question123" in str(error)
        assert error.status_code == 404

    def test_already_exists_error(self):
        """Test AlreadyExistsError."""
        error = AlreadyExistsError(resource_type="User", identifier="test@example.com")
        
        assert "already exists" in str(error)
        assert error.status_code == 409

    def test_conflict_error(self):
        """Test ConflictError."""
        error = ConflictError("Resource is locked")
        
        assert "locked" in str(error)
        assert error.status_code == 409


class TestBusinessLogicExceptions:
    """Test business logic exceptions."""

    def test_quota_exceeded_error(self):
        """Test QuotaExceededError."""
        error = QuotaExceededError(resource="interviews", limit=10)
        
        assert "Quota exceeded" in str(error)
        assert "interviews" in str(error)
        assert "10" in str(error)
        assert error.details["resource"] == "interviews"
        assert error.details["limit"] == 10

    def test_feature_not_available_error(self):
        """Test FeatureNotAvailableError."""
        error = FeatureNotAvailableError(feature="AI Feedback", required_plan="Pro")
        
        assert "AI Feedback" in str(error)
        assert "Pro" in str(error)
        assert error.details["feature"] == "AI Feedback"
        assert error.details["required_plan"] == "Pro"

    def test_interview_already_completed_error(self):
        """Test InterviewAlreadyCompletedError."""
        error = InterviewAlreadyCompletedError()
        
        assert "completed" in str(error).lower()
        assert error.status_code == 400

    def test_interview_not_started_error(self):
        """Test InterviewNotStartedError."""
        error = InterviewNotStartedError()
        
        assert "not been started" in str(error)
        assert error.status_code == 400


class TestExternalServiceExceptions:
    """Test external service exceptions."""

    def test_external_service_error(self):
        """Test ExternalServiceError."""
        error = ExternalServiceError(service="TestService", message="Connection failed")
        
        assert "TestService" in str(error)
        assert "Connection failed" in str(error)
        assert error.status_code == 502
        assert error.service == "TestService"

    def test_llm_service_error(self):
        """Test LLMServiceError."""
        error = LLMServiceError(provider="OpenAI", message="API rate limit")
        
        assert "OpenAI" in str(error)
        assert "API rate limit" in str(error)
        assert error.status_code == 502

    def test_storage_service_error(self):
        """Test StorageServiceError."""
        error = StorageServiceError(message="Upload failed")
        
        assert "Storage" in str(error)
        assert "Upload failed" in str(error)
        assert error.status_code == 502

    def test_email_service_error(self):
        """Test EmailServiceError."""
        error = EmailServiceError(message="SMTP connection failed")
        
        assert "Email" in str(error)
        assert "SMTP" in str(error)
        assert error.status_code == 502

    def test_payment_service_error(self):
        """Test PaymentServiceError."""
        error = PaymentServiceError(message="Card declined")
        
        assert "Payment" in str(error)
        assert "Card declined" in str(error)
        assert error.status_code == 502


class TestRateLimitException:
    """Test rate limiting exception."""

    def test_rate_limit_error_without_retry(self):
        """Test RateLimitError without retry_after."""
        error = RateLimitError()
        
        assert "Rate limit exceeded" in str(error)
        assert error.status_code == 429

    def test_rate_limit_error_with_retry(self):
        """Test RateLimitError with retry_after."""
        error = RateLimitError(retry_after=60)
        
        assert "Rate limit exceeded" in str(error)
        assert "60 seconds" in str(error)
        assert error.details["retry_after"] == 60
        assert error.status_code == 429


class TestDatabaseExceptions:
    """Test database exceptions."""

    def test_database_error(self):
        """Test DatabaseError."""
        error = DatabaseError(message="Query failed")
        
        assert "Query failed" in str(error)
        assert error.status_code == 500

    def test_database_connection_error(self):
        """Test DatabaseConnectionError."""
        error = DatabaseConnectionError()
        
        assert "connect" in str(error).lower()
        assert error.status_code == 500

    def test_database_integrity_error(self):
        """Test DatabaseIntegrityError."""
        error = DatabaseIntegrityError(message="Foreign key violation")
        
        assert "integrity" in str(error).lower()
        assert "Foreign key" in str(error)
        assert error.status_code == 500


class TestFileUploadExceptions:
    """Test file upload exceptions."""

    def test_file_too_large_error(self):
        """Test FileTooLargeError."""
        error = FileTooLargeError(max_size_mb=10)
        
        assert "too large" in str(error).lower()
        assert "10MB" in str(error)
        assert error.status_code == 400

    def test_invalid_file_type_error(self):
        """Test InvalidFileTypeError."""
        error = InvalidFileTypeError(
            file_type=".exe",
            allowed_types=[".jpg", ".png", ".pdf"]
        )
        
        assert ".exe" in str(error)
        assert ".jpg" in str(error)
        assert error.status_code == 400


class TestConfigurationExceptions:
    """Test configuration exceptions."""

    def test_configuration_error(self):
        """Test ConfigurationError."""
        error = ConfigurationError(message="Invalid setting")
        
        assert "Configuration error" in str(error)
        assert "Invalid setting" in str(error)
        assert error.status_code == 500

    def test_missing_config_error(self):
        """Test MissingConfigError."""
        error = MissingConfigError(config_key="DATABASE_URL")
        
        assert "Missing required configuration" in str(error)
        assert "DATABASE_URL" in str(error)
        assert error.status_code == 500


class TestExceptionHierarchy:
    """Test exception inheritance hierarchy."""

    def test_all_inherit_from_app_exception(self):
        """Test that all custom exceptions inherit from AppException."""
        from app.core.exceptions import AppException
        
        exceptions_to_test = [
            AuthenticationError(),
            AuthorizationError(),
            ValidationError("test"),
            NotFoundError("User", "123"),
            BusinessLogicError("test"),
            ExternalServiceError("Test", "error"),
            RateLimitError(),
            DatabaseError("test"),
            FileUploadError("test"),
            ConfigurationError("test"),
        ]
        
        for exc in exceptions_to_test:
            assert isinstance(exc, AppException)
            assert isinstance(exc, Exception)

    def test_exception_attributes(self):
        """Test that all exceptions have required attributes."""
        error = NotFoundError("User", "123")
        
        assert hasattr(error, "message")
        assert hasattr(error, "status_code")
        assert hasattr(error, "details")
        assert isinstance(error.details, dict)
