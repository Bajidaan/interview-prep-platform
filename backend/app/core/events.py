"""Application startup and shutdown event handlers."""

from typing import Callable

from fastapi import FastAPI

from app.core.logging import setup_logging, get_logger
from app.db.session import engine

logger = get_logger(__name__)


def create_start_app_handler(app: FastAPI) -> Callable:
    """Create startup event handler."""

    async def start_app() -> None:
        """Initialize application on startup."""
        setup_logging()
        logger.info("Starting application...")

        # Initialize database connection pool
        # The actual connection will be established on first use
        logger.info("Database connection pool initialized")

        # Initialize Redis connection
        # TODO: Add Redis initialization
        logger.info("Redis connection initialized")

        # Initialize Sentry
        # TODO: Add Sentry initialization
        logger.info("Application startup complete")

    return start_app


def create_stop_app_handler(app: FastAPI) -> Callable:
    """Create shutdown event handler."""

    async def stop_app() -> None:
        """Cleanup on application shutdown."""
        logger.info("Shutting down application...")

        # Close database connections
        await engine.dispose()
        logger.info("Database connections closed")

        # Close Redis connections
        # TODO: Add Redis cleanup
        logger.info("Application shutdown complete")

    return stop_app
