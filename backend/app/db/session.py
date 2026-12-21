"""Database session management with SQLAlchemy 2.0 async patterns.

This module provides:
- Async database engine and session factory
- Connection pooling configuration
- Session dependency injection for FastAPI
- Context managers for database sessions
- Health check utilities
"""

import logging
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import HTTPException
from sqlalchemy import event, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.core.config import settings
from app.core.exceptions import AppException, DatabaseConnectionError, DatabaseError

logger = logging.getLogger(__name__)


# ============================================================================
# Engine Configuration
# ============================================================================

def get_engine_config() -> dict:
    """
    Get database engine configuration.
    
    Returns:
        Dictionary of engine configuration parameters
    """
    config = {
        "echo": settings.DATABASE_ECHO,
        "pool_pre_ping": True,  # Verify connections before using
        "pool_size": settings.DATABASE_POOL_SIZE,
        "max_overflow": settings.DATABASE_MAX_OVERFLOW,
        "pool_recycle": 3600,  # Recycle connections after 1 hour
        "pool_timeout": 30,  # Timeout for getting connection from pool
    }
    
    # Add production-specific settings
    if settings.is_production():
        config.update({
            "echo": False,  # Disable SQL logging in production
            "pool_pre_ping": True,
            "pool_size": 20,  # Larger pool for production
            "max_overflow": 40,
        })
    
    return config


# ============================================================================
# Engine and Session Factory
# ============================================================================

# Global engine instance
_engine: AsyncEngine | None = None

# Global session factory
_async_session_factory: async_sessionmaker[AsyncSession] | None = None


def create_engine() -> AsyncEngine:
    """
    Create async database engine with connection pooling.
    
    Returns:
        AsyncEngine instance
        
    Raises:
        DatabaseConnectionError: If engine creation fails
    """
    try:
        engine_config = get_engine_config()
        
        engine = create_async_engine(
            settings.DATABASE_URL,
            **engine_config,
        )
        
        # Set up event listeners
        _setup_engine_events(engine)
        
        logger.info(
            f"Database engine created: pool_size={engine_config['pool_size']}, "
            f"max_overflow={engine_config['max_overflow']}"
        )
        
        return engine
        
    except Exception as e:
        logger.error(f"Failed to create database engine: {e}")
        raise DatabaseConnectionError() from e


def _setup_engine_events(engine: AsyncEngine) -> None:
    """
    Set up engine event listeners for monitoring and debugging.
    
    Args:
        engine: AsyncEngine instance
    """
    @event.listens_for(engine.sync_engine, "connect")
    def receive_connect(dbapi_conn, connection_record):
        """Log new database connections."""
        logger.debug("New database connection established")
    
    @event.listens_for(engine.sync_engine, "checkout")
    def receive_checkout(dbapi_conn, connection_record, connection_proxy):
        """Log connection checkout from pool."""
        logger.debug("Connection checked out from pool")
    
    @event.listens_for(engine.sync_engine, "checkin")
    def receive_checkin(dbapi_conn, connection_record):
        """Log connection checkin to pool."""
        logger.debug("Connection checked in to pool")


def get_engine() -> AsyncEngine:
    """
    Get or create the global database engine.
    
    Returns:
        AsyncEngine instance
    """
    global _engine
    
    if _engine is None:
        _engine = create_engine()
    
    return _engine


def create_session_factory() -> async_sessionmaker[AsyncSession]:
    """
    Create async session factory.
    
    Returns:
        async_sessionmaker instance
    """
    engine = get_engine()
    
    session_factory = async_sessionmaker(
        engine,
        class_=AsyncSession,
        expire_on_commit=False,  # Don't expire objects after commit
        autocommit=False,
        autoflush=False,
    )
    
    logger.info("Database session factory created")
    
    return session_factory


def get_session_factory() -> async_sessionmaker[AsyncSession]:
    """
    Get or create the global session factory.
    
    Returns:
        async_sessionmaker instance
    """
    global _async_session_factory
    
    if _async_session_factory is None:
        _async_session_factory = create_session_factory()
    
    return _async_session_factory


# ============================================================================
# Session Context Managers
# ============================================================================

@asynccontextmanager
async def get_session() -> AsyncGenerator[AsyncSession, None]:
    """
    Async context manager for database sessions.
    
    Provides automatic session cleanup and error handling.
    
    Yields:
        AsyncSession instance
        
    Raises:
        DatabaseError: If session operation fails
        
    Example:
        >>> async with get_session() as session:
        ...     user = await session.get(User, user_id)
        ...     # Session automatically committed and closed
    """
    session_factory = get_session_factory()
    session = session_factory()
    
    try:
        yield session
        await session.commit()
    except SQLAlchemyError as e:
        await session.rollback()
        logger.error(f"Database session error: {e}")
        raise DatabaseError(str(e)) from e
    except Exception as e:
        await session.rollback()
        logger.error(f"Unexpected error in database session: {e}")
        raise
    finally:
        await session.close()


# ============================================================================
# FastAPI Dependency Injection
# ============================================================================

async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """
    FastAPI dependency for database sessions.
    
    Provides automatic session management for API endpoints.
    
    Yields:
        AsyncSession instance
        
    Example:
        >>> @router.get("/users/{user_id}")
        >>> async def get_user(
        ...     user_id: str,
        ...     db: AsyncSession = Depends(get_db)
        ... ):
        ...     user = await db.get(User, user_id)
        ...     return user
    """
    session_factory = get_session_factory()
    session = session_factory()
    
    try:
        yield session
        await session.commit()
    except SQLAlchemyError as e:
        await session.rollback()
        logger.error(f"Database error in API endpoint: {e}")
        raise DatabaseError(str(e)) from e
    except (AppException, HTTPException):
        # Normal outcomes such as 401 or 404, not faults
        await session.rollback()
        raise
    except Exception as e:
        await session.rollback()
        logger.error(f"Unexpected error in API endpoint: {e}")
        raise
    finally:
        await session.close()


# ============================================================================
# Database Lifecycle Management
# ============================================================================

async def init_db() -> None:
    """
    Initialize database connection.
    
    Should be called on application startup.
    
    Raises:
        DatabaseConnectionError: If initialization fails
    """
    try:
        engine = get_engine()
        
        # Test connection
        async with engine.begin() as conn:
            await conn.execute(text("SELECT 1"))
        
        logger.info("Database connection initialized successfully")
        
    except Exception as e:
        logger.error(f"Failed to initialize database: {e}")
        raise DatabaseConnectionError() from e


async def close_db() -> None:
    """
    Close database connections.
    
    Should be called on application shutdown.
    """
    global _engine, _async_session_factory
    
    if _engine is not None:
        await _engine.dispose()
        logger.info("Database engine disposed")
        _engine = None
    
    _async_session_factory = None
    logger.info("Database connections closed")


async def check_db_health() -> bool:
    """
    Check database health.
    
    Returns:
        True if database is healthy, False otherwise
    """
    try:
        async with get_session() as session:
            await session.execute(text("SELECT 1"))
        return True
    except Exception as e:
        logger.error(f"Database health check failed: {e}")
        return False


# ============================================================================
# Connection Pool Monitoring
# ============================================================================

def get_pool_status() -> dict:
    """
    Get current connection pool status.
    
    Returns:
        Dictionary with pool statistics
    """
    engine = get_engine()
    pool_obj = engine.pool
    
    return {
        "pool_size": pool_obj.size(),
        "checked_in": pool_obj.checkedin(),
        "checked_out": pool_obj.checkedout(),
        "overflow": pool_obj.overflow(),
        "total_connections": pool_obj.size() + pool_obj.overflow(),
    }


async def reset_pool() -> None:
    """
    Reset the connection pool.
    
    Useful for recovering from connection issues.
    """
    global _engine
    
    if _engine is not None:
        await _engine.dispose()
        _engine = create_engine()
        logger.info("Connection pool reset")


# ============================================================================
# Transaction Management
# ============================================================================

@asynccontextmanager
async def transaction() -> AsyncGenerator[AsyncSession, None]:
    """
    Async context manager for explicit transactions.
    
    Provides fine-grained transaction control.
    
    Yields:
        AsyncSession instance
        
    Example:
        >>> async with transaction() as session:
        ...     user = User(email="test@example.com")
        ...     session.add(user)
        ...     # Transaction committed automatically
    """
    async with get_session() as session:
        async with session.begin():
            yield session


# ============================================================================
# Utility Functions
# ============================================================================

async def execute_raw_sql(sql: str, params: dict | None = None) -> list:
    """
    Execute raw SQL query.
    
    Args:
        sql: SQL query string
        params: Optional query parameters
        
    Returns:
        List of result rows
        
    Example:
        >>> results = await execute_raw_sql(
        ...     "SELECT * FROM users WHERE email = :email",
        ...     {"email": "test@example.com"}
        ... )
    """
    async with get_session() as session:
        result = await session.execute(text(sql), params or {})
        return result.fetchall()


async def execute_in_transaction(func, *args, **kwargs):
    """
    Execute a function within a transaction.
    
    Args:
        func: Async function to execute
        *args: Positional arguments for func
        **kwargs: Keyword arguments for func
        
    Returns:
        Result of func
        
    Example:
        >>> async def create_user(session, email):
        ...     user = User(email=email)
        ...     session.add(user)
        ...     return user
        >>> 
        >>> user = await execute_in_transaction(create_user, email="test@example.com")
    """
    async with transaction() as session:
        return await func(session, *args, **kwargs)
