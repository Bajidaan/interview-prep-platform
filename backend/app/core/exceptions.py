"""Custom exception classes for the application.

This module provides a hierarchy of custom exceptions for better error handling
and more informative error messages throughout the application.
"""

from typing import Any, Optional


# ============================================================================
# Base Exceptions
# ============================================================================

class AppException(Exception):
    """Base exception for all application exceptions."""
    
    def __init__(
        self,
        message: str,
        status_code: int = 500,
        details: Optional[dict[str, Any]] = None,
    ):
        self.message = message
        self.status_code = status_code
        self.details = details or {}
        super().__init__(self.message)


# ============================================================================
# Authentication & Authorization Exceptions
# ============================================================================

class AuthenticationError(AppException):
    """Base class for authentication errors."""
    
    def __init__(self, message: str = "Authentication failed", details: Optional[dict[str, Any]] = None):
        super().__init__(message, status_code=401, details=details)


class InvalidCredentialsError(AuthenticationError):
    """Raised when user provides invalid credentials."""
    
    def __init__(self, message: str = "Invalid email or password"):
        super().__init__(message)


class TokenExpiredError(AuthenticationError):
    """Raised when a JWT token has expired."""
    
    def __init__(self, message: str = "Token has expired"):
        super().__init__(message)


class InvalidTokenError(AuthenticationError):
    """Raised when a JWT token is invalid."""
    
    def __init__(self, message: str = "Invalid or malformed token"):
        super().__init__(message)


class TokenTypeError(AuthenticationError):
    """Raised when token type doesn't match expected type."""
    
    def __init__(self, expected: str, received: str):
        message = f"Invalid token type. Expected {expected}, received {received}"
        super().__init__(message)


class InactiveUserError(AuthenticationError):
    """Raised when user account is inactive."""
    
    def __init__(self, message: str = "User account is inactive"):
        super().__init__(message)


class EmailNotVerifiedError(AuthenticationError):
    """Raised when user email is not verified."""
    
    def __init__(self, message: str = "Email address not verified"):
        super().__init__(message)


class AuthorizationError(AppException):
    """Base class for authorization errors."""
    
    def __init__(self, message: str = "Insufficient permissions", details: Optional[dict[str, Any]] = None):
        super().__init__(message, status_code=403, details=details)


class InsufficientPermissionsError(AuthorizationError):
    """Raised when user lacks required permissions."""
    
    def __init__(self, required_permission: str):
        message = f"Insufficient permissions. Required: {required_permission}"
        super().__init__(message)


class ResourceOwnershipError(AuthorizationError):
    """Raised when user tries to access resource they don't own."""
    
    def __init__(self, resource_type: str):
        message = f"You don't have permission to access this {resource_type}"
        super().__init__(message)


# ============================================================================
# Validation Exceptions
# ============================================================================

class ValidationError(AppException):
    """Base class for validation errors."""
    
    def __init__(self, message: str, field: Optional[str] = None, details: Optional[dict[str, Any]] = None):
        self.field = field
        super().__init__(message, status_code=422, details=details)


class WeakPasswordError(ValidationError):
    """Raised when password doesn't meet security requirements."""
    
    def __init__(self, errors: list[str]):
        message = "Password does not meet security requirements"
        details = {"errors": errors}
        super().__init__(message, field="password", details=details)


class InvalidEmailError(ValidationError):
    """Raised when email format is invalid."""
    
    def __init__(self, email: str):
        message = f"Invalid email format: {email}"
        super().__init__(message, field="email")


class DuplicateEmailError(ValidationError):
    """Raised when email already exists."""
    
    def __init__(self, email: str):
        message = f"Email already registered: {email}"
        super().__init__(message, field="email")


class EmailAlreadyExistsError(ValidationError):
    """Raised when trying to register with an existing email."""
    
    def __init__(self, email: str):
        message = f"Email already exists: {email}"
        super().__init__(message, field="email")


class InvalidInputError(ValidationError):
    """Raised when input data is invalid."""
    
    def __init__(self, field: str, message: str):
        super().__init__(message, field=field)


# ============================================================================
# Resource Exceptions
# ============================================================================

class ResourceError(AppException):
    """Base class for resource-related errors."""
    pass


class NotFoundError(ResourceError):
    """Raised when a requested resource is not found."""
    
    def __init__(self, resource_type: str, identifier: Any):
        message = f"{resource_type} not found: {identifier}"
        super().__init__(message, status_code=404)
        self.resource_type = resource_type
        self.identifier = identifier


class UserNotFoundError(NotFoundError):
    """Raised when user is not found."""
    
    def __init__(self, identifier: Any):
        super().__init__("User", identifier)


class InterviewNotFoundError(NotFoundError):
    """Raised when interview is not found."""
    
    def __init__(self, identifier: Any):
        super().__init__("Interview", identifier)


class QuestionNotFoundError(NotFoundError):
    """Raised when question is not found."""
    
    def __init__(self, identifier: Any):
        super().__init__("Question", identifier)


class AlreadyExistsError(ResourceError):
    """Raised when trying to create a resource that already exists."""
    
    def __init__(self, resource_type: str, identifier: Any):
        message = f"{resource_type} already exists: {identifier}"
        super().__init__(message, status_code=409)


class ConflictError(ResourceError):
    """Raised when there's a conflict with the current state."""
    
    def __init__(self, message: str):
        super().__init__(message, status_code=409)


# ============================================================================
# Business Logic Exceptions
# ============================================================================

class BusinessLogicError(AppException):
    """Base class for business logic errors."""
    
    def __init__(self, message: str, details: Optional[dict[str, Any]] = None):
        super().__init__(message, status_code=400, details=details)


class SubscriptionError(BusinessLogicError):
    """Raised when there's an issue with user subscription."""
    pass


class QuotaExceededError(SubscriptionError):
    """Raised when user exceeds their quota."""
    
    def __init__(self, resource: str, limit: int):
        message = f"Quota exceeded for {resource}. Limit: {limit}"
        super().__init__(message, details={"resource": resource, "limit": limit})


class FeatureNotAvailableError(SubscriptionError):
    """Raised when feature is not available in user's plan."""
    
    def __init__(self, feature: str, required_plan: str):
        message = f"Feature '{feature}' requires {required_plan} plan"
        super().__init__(message, details={"feature": feature, "required_plan": required_plan})


class InterviewError(BusinessLogicError):
    """Raised when there's an issue with interview operations."""
    pass


class InterviewAlreadyCompletedError(InterviewError):
    """Raised when trying to modify a completed interview."""
    
    def __init__(self):
        super().__init__("Cannot modify a completed interview")


class InterviewNotStartedError(InterviewError):
    """Raised when trying to complete an interview that hasn't started."""
    
    def __init__(self):
        super().__init__("Interview has not been started yet")


# ============================================================================
# External Service Exceptions
# ============================================================================

class ExternalServiceError(AppException):
    """Base class for external service errors."""
    
    def __init__(self, service: str, message: str, details: Optional[dict[str, Any]] = None):
        self.service = service
        super().__init__(f"{service} error: {message}", status_code=502, details=details)


class LLMServiceError(ExternalServiceError):
    """Raised when LLM service (OpenAI, Anthropic) fails."""
    
    def __init__(self, provider: str, message: str):
        super().__init__(f"LLM ({provider})", message)


class AIServiceError(AppException):
    """Raised when the AI can't do its job. The message is shown to users; details go to the log."""

    def __init__(self, message: str = "The AI service is unavailable right now. Please try again."):
        super().__init__(message, status_code=503)


class StorageServiceError(ExternalServiceError):
    """Raised when storage service (S3) fails."""
    
    def __init__(self, message: str):
        super().__init__("Storage", message)


class EmailServiceError(ExternalServiceError):
    """Raised when email service fails."""
    
    def __init__(self, message: str):
        super().__init__("Email", message)


class PaymentServiceError(ExternalServiceError):
    """Raised when payment service (Stripe) fails."""
    
    def __init__(self, message: str):
        super().__init__("Payment", message)


# ============================================================================
# Rate Limiting Exceptions
# ============================================================================

class RateLimitError(AppException):
    """Raised when rate limit is exceeded."""
    
    def __init__(self, retry_after: Optional[int] = None):
        message = "Rate limit exceeded"
        details = {}
        if retry_after:
            message += f". Retry after {retry_after} seconds"
            details["retry_after"] = retry_after
        super().__init__(message, status_code=429, details=details)


# ============================================================================
# Database Exceptions
# ============================================================================

class DatabaseError(AppException):
    """Base class for database errors."""
    
    def __init__(self, message: str, details: Optional[dict[str, Any]] = None):
        super().__init__(message, status_code=500, details=details)


class DatabaseConnectionError(DatabaseError):
    """Raised when database connection fails."""
    
    def __init__(self):
        super().__init__("Failed to connect to database")


class DatabaseIntegrityError(DatabaseError):
    """Raised when database integrity constraint is violated."""
    
    def __init__(self, message: str):
        super().__init__(f"Database integrity error: {message}")


# ============================================================================
# File Upload Exceptions
# ============================================================================

class FileUploadError(AppException):
    """Base class for file upload errors."""
    
    def __init__(self, message: str, details: Optional[dict[str, Any]] = None):
        super().__init__(message, status_code=400, details=details)


class FileTooLargeError(FileUploadError):
    """Raised when uploaded file exceeds size limit."""
    
    def __init__(self, max_size_mb: int):
        super().__init__(f"File too large. Maximum size: {max_size_mb}MB")


class InvalidFileTypeError(FileUploadError):
    """Raised when uploaded file type is not allowed."""
    
    def __init__(self, file_type: str, allowed_types: list[str]):
        message = f"Invalid file type: {file_type}. Allowed: {', '.join(allowed_types)}"
        super().__init__(message)


# ============================================================================
# Configuration Exceptions
# ============================================================================

class ConfigurationError(AppException):
    """Raised when there's a configuration error."""
    
    def __init__(self, message: str):
        super().__init__(f"Configuration error: {message}", status_code=500)


class MissingConfigError(ConfigurationError):
    """Raised when required configuration is missing."""
    
    def __init__(self, config_key: str):
        super().__init__(f"Missing required configuration: {config_key}")
