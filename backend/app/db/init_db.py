"""Database initialization and seed data."""

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import get_logger
from app.db.base import Base
from app.db.session import engine

logger = get_logger(__name__)


async def create_tables() -> None:
    """Create all database tables."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    logger.info("Database tables created")


async def init_db(session: AsyncSession) -> None:
    """Initialize database with seed data."""
    # TODO: Add initial seed data (admin user, default questions, etc.)
    logger.info("Database initialized with seed data")
