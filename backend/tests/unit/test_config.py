"""Tests for configuration module."""

import os
import warnings

import pytest

from app.core.config import Settings, get_settings


class TestSettings:
    """Test Settings configuration."""

    def test_settings_creation(self):
        """Test creating Settings instance."""
        settings = Settings()
        
        assert settings.APP_NAME == "Interview Prep Platform"
        assert settings.APP_VERSION == "1.0.0"
        assert settings.ENVIRONMENT in ["development", "staging", "production"]

    def test_settings_from_env(self, monkeypatch):
        """Test loading settings from environment variables."""
        monkeypatch.setenv("APP_NAME", "Test App")
        monkeypatch.setenv("DEBUG", "true")
        monkeypatch.setenv("ENVIRONMENT", "production")
        
        settings = Settings()
        
        assert settings.APP_NAME == "Test App"
        assert settings.DEBUG is True
        assert settings.ENVIRONMENT == "production"

    def test_secret_key_validation_weak(self):
        """Test that weak secret key raises warning."""
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            settings = Settings(SECRET_KEY="your-secret-key-change-in-production")
            
            assert len(w) == 1
            assert "default SECRET_KEY" in str(w[0].message)

    def test_secret_key_validation_too_short(self):
        """Test that short secret key raises error."""
        with pytest.raises(ValueError, match="at least 32 characters"):
            Settings(SECRET_KEY="short")

    def test_secret_key_validation_strong(self):
        """Test that strong secret key is accepted."""
        strong_key = "a" * 32  # 32 character key
        settings = Settings(SECRET_KEY=strong_key)
        
        assert settings.SECRET_KEY == strong_key

    def test_environment_validation_invalid(self):
        """Test that invalid environment raises error."""
        with pytest.raises(ValueError, match="must be one of"):
            Settings(ENVIRONMENT="invalid")

    def test_environment_validation_valid(self):
        """Test that valid environments are accepted."""
        for env in ["development", "staging", "production"]:
            settings = Settings(ENVIRONMENT=env)
            assert settings.ENVIRONMENT == env

    def test_cors_origins_from_string(self):
        """Test parsing CORS origins from string."""
        # JSON-like format
        settings = Settings(CORS_ORIGINS='["http://localhost:3000","http://localhost:5173"]')
        assert settings.CORS_ORIGINS == ["http://localhost:3000", "http://localhost:5173"]
        
        # Comma-separated format
        settings = Settings(CORS_ORIGINS="http://localhost:3000,http://localhost:5173")
        assert settings.CORS_ORIGINS == ["http://localhost:3000", "http://localhost:5173"]

    def test_cors_origins_from_list(self):
        """Test CORS origins from list."""
        origins = ["http://localhost:3000", "http://localhost:5173"]
        settings = Settings(CORS_ORIGINS=origins)
        
        assert settings.CORS_ORIGINS == origins

    def test_allowed_hosts_from_string(self):
        """Test parsing allowed hosts from string."""
        settings = Settings(ALLOWED_HOSTS="localhost,example.com,*.example.com")
        
        assert settings.ALLOWED_HOSTS == ["localhost", "example.com", "*.example.com"]

    def test_is_production(self):
        """Test is_production() method."""
        settings = Settings(ENVIRONMENT="production")
        assert settings.is_production() is True
        
        settings = Settings(ENVIRONMENT="development")
        assert settings.is_production() is False

    def test_is_development(self):
        """Test is_development() method."""
        settings = Settings(ENVIRONMENT="development")
        assert settings.is_development() is True
        
        settings = Settings(ENVIRONMENT="production")
        assert settings.is_development() is False

    def test_get_database_url_async(self):
        """Test getting async database URL."""
        settings = Settings(DATABASE_URL="postgresql+asyncpg://user:pass@localhost/db")
        
        url = settings.get_database_url(async_driver=True)
        
        assert url == "postgresql+asyncpg://user:pass@localhost/db"
        assert "+asyncpg" in url

    def test_get_database_url_sync(self):
        """Test getting sync database URL."""
        settings = Settings(DATABASE_URL="postgresql+asyncpg://user:pass@localhost/db")
        
        url = settings.get_database_url(async_driver=False)
        
        assert "+asyncpg" not in url
        assert "+psycopg2" in url

    def test_password_security_defaults(self):
        """Test password security configuration defaults."""
        settings = Settings()
        
        assert settings.PASSWORD_MIN_LENGTH == 8
        assert settings.PASSWORD_REQUIRE_UPPERCASE is True
        assert settings.PASSWORD_REQUIRE_LOWERCASE is True
        assert settings.PASSWORD_REQUIRE_DIGITS is True
        assert settings.PASSWORD_REQUIRE_SPECIAL is True
        assert settings.BCRYPT_ROUNDS == 12

    def test_jwt_configuration(self):
        """Test JWT configuration."""
        settings = Settings()
        
        assert settings.ACCESS_TOKEN_EXPIRE_MINUTES == 30
        assert settings.REFRESH_TOKEN_EXPIRE_DAYS == 7
        assert settings.ALGORITHM == "HS256"

    def test_oauth_configuration(self):
        """Test OAuth configuration (future extensibility)."""
        settings = Settings()
        
        # OAuth fields should exist
        assert hasattr(settings, "GOOGLE_CLIENT_ID")
        assert hasattr(settings, "GOOGLE_CLIENT_SECRET")
        assert hasattr(settings, "GITHUB_CLIENT_ID")
        assert hasattr(settings, "GITHUB_CLIENT_SECRET")

    def test_mfa_configuration(self):
        """Test MFA configuration (future extensibility)."""
        settings = Settings()
        
        assert hasattr(settings, "MFA_ENABLED")
        assert hasattr(settings, "MFA_ISSUER_NAME")
        assert settings.MFA_ENABLED is False  # Disabled by default

    def test_rate_limiting_configuration(self):
        """Test rate limiting configuration."""
        settings = Settings()
        
        assert settings.RATE_LIMIT_ENABLED is True
        assert settings.RATE_LIMIT_PER_MINUTE == 60

    def test_file_upload_configuration(self):
        """Test file upload configuration."""
        settings = Settings()
        
        assert settings.MAX_UPLOAD_SIZE_MB == 10
        assert isinstance(settings.ALLOWED_UPLOAD_EXTENSIONS, list)
        assert ".jpg" in settings.ALLOWED_UPLOAD_EXTENSIONS

    def test_session_security_configuration(self):
        """Test session security configuration."""
        settings = Settings()
        
        assert settings.SESSION_COOKIE_SECURE is True
        assert settings.SESSION_COOKIE_HTTPONLY is True
        assert settings.SESSION_COOKIE_SAMESITE == "lax"

    def test_database_pool_configuration(self):
        """Test database pool configuration."""
        settings = Settings()
        
        assert settings.DATABASE_POOL_SIZE == 5
        assert settings.DATABASE_MAX_OVERFLOW == 10
        assert settings.DATABASE_ECHO is False

    def test_redis_configuration(self):
        """Test Redis configuration."""
        settings = Settings()
        
        assert settings.REDIS_URL.startswith("redis://")
        assert settings.REDIS_CACHE_TTL == 300

    def test_logging_configuration(self):
        """Test logging configuration."""
        settings = Settings()
        
        assert settings.LOG_LEVEL == "INFO"
        assert settings.LOG_FORMAT in ["json", "text"]

    def test_email_configuration(self):
        """Test email configuration."""
        settings = Settings()
        
        assert settings.SMTP_HOST is not None
        assert settings.SMTP_PORT == 587
        assert settings.SMTP_TLS is True
        assert settings.FROM_EMAIL is not None
        assert settings.FROM_NAME is not None


class TestGetSettings:
    """Test get_settings() function."""

    def test_get_settings_returns_settings(self):
        """Test that get_settings returns Settings instance."""
        settings = get_settings()
        
        assert isinstance(settings, Settings)

    def test_get_settings_is_cached(self):
        """Test that get_settings returns same instance (cached)."""
        settings1 = get_settings()
        settings2 = get_settings()
        
        assert settings1 is settings2  # Same object

    def test_settings_singleton(self):
        """Test that settings is a singleton."""
        from app.core.config import settings as global_settings
        
        settings = get_settings()
        
        assert settings is global_settings


class TestConfigurationSecurity:
    """Test security-related configuration."""

    def test_production_security_settings(self):
        """Test that production environment has secure defaults."""
        settings = Settings(ENVIRONMENT="production")
        
        # Session cookies should be secure in production
        assert settings.SESSION_COOKIE_SECURE is True
        assert settings.SESSION_COOKIE_HTTPONLY is True
        
        # Rate limiting should be enabled
        assert settings.RATE_LIMIT_ENABLED is True

    def test_development_vs_production(self):
        """Test differences between development and production."""
        dev_settings = Settings(ENVIRONMENT="development")
        prod_settings = Settings(ENVIRONMENT="production")
        
        assert dev_settings.is_development() is True
        assert prod_settings.is_production() is True
        
        # Both should have same security baseline
        assert dev_settings.PASSWORD_MIN_LENGTH == prod_settings.PASSWORD_MIN_LENGTH


class TestConfigurationValidation:
    """Test configuration validation."""

    def test_extra_fields_ignored(self):
        """Test that extra fields in .env are ignored."""
        # This should not raise an error
        settings = Settings(UNKNOWN_FIELD="value")
        
        assert not hasattr(settings, "UNKNOWN_FIELD")

    def test_case_sensitive(self):
        """Test that configuration is case-sensitive."""
        settings = Settings()
        
        # These should be different
        assert hasattr(settings, "APP_NAME")
        assert not hasattr(settings, "app_name")

    def test_default_values(self):
        """Test that default values are set correctly."""
        settings = Settings()
        
        assert settings.APP_NAME == "Interview Prep Platform"
        assert settings.DEBUG is False
        assert settings.ENVIRONMENT == "development"
