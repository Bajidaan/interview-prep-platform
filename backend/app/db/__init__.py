"""Database package.

Exports:
- Base: SQLAlchemy declarative base
- get_db: FastAPI dependency for database sessions
- get_session: Context manager for database sessions
- init_db: Initialize database connection
- close_db: Close database connections
"""

from app.db.base import Base
from app.db.session import (
    check_db_health,
    close_db,
    get_db,
    get_pool_status,
    get_session,
    init_db,
    reset_pool,
    transaction,
)

__all__ = [
    "Base",
    "get_db",
    "get_session",
    "init_db",
    "close_db",
    "check_db_health",
    "get_pool_status",
    "reset_pool",
    "transaction",
]
