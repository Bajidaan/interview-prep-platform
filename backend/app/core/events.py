"""Application startup and shutdown."""

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.core.config import settings
from app.core.exceptions import ConfigurationError
from app.core.logging import get_logger, setup_logging
from app.db.session import close_db, init_db

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Check the database on startup and release its connections on shutdown."""
    setup_logging()
    if settings.is_production() and (problems := settings.production_problems()):
        raise ConfigurationError("; ".join(problems))
    await init_db()
    logger.info("Application startup complete")
    yield
    await close_db()
    logger.info("Application shutdown complete")
