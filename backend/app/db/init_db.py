"""Database initialization and seeding utilities.

This module provides:
- Database table creation
- Initial data seeding
- Database reset utilities
- Migration helpers
"""

import logging
from typing import Optional

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.db.base import Base
from app.db.session import get_engine, get_session
from app.models import (
    AnalyticsEvent,
    Feedback,
    Interview,
    Question,
    Response,
    Subscription,
    User,
)

logger = logging.getLogger(__name__)


# ============================================================================
# Database Initialization
# ============================================================================

async def create_tables() -> None:
    """
    Create all database tables.
    
    WARNING: This should only be used in development.
    In production, use Alembic migrations.
    
    Raises:
        Exception: If table creation fails
    """
    try:
        engine = get_engine()
        
        async with engine.begin() as conn:
            # Create all tables defined in Base metadata
            await conn.run_sync(Base.metadata.create_all)
        
        logger.info("Database tables created successfully")
        
    except Exception as e:
        logger.error(f"Failed to create database tables: {e}")
        raise


async def drop_tables() -> None:
    """
    Drop all database tables.
    
    WARNING: This will delete all data! Use with caution.
    Only use in development/testing environments.
    
    Raises:
        Exception: If table dropping fails
    """
    if settings.is_production():
        raise RuntimeError("Cannot drop tables in production environment!")
    
    try:
        engine = get_engine()
        
        async with engine.begin() as conn:
            # Drop all tables
            await conn.run_sync(Base.metadata.drop_all)
        
        logger.info("Database tables dropped successfully")
        
    except Exception as e:
        logger.error(f"Failed to drop database tables: {e}")
        raise


async def reset_database() -> None:
    """
    Reset database by dropping and recreating all tables.
    
    WARNING: This will delete all data! Use with caution.
    Only use in development/testing environments.
    """
    if settings.is_production():
        raise RuntimeError("Cannot reset database in production environment!")
    
    logger.warning("Resetting database - all data will be lost!")
    
    await drop_tables()
    await create_tables()
    
    logger.info("Database reset complete")


# ============================================================================
# Database Seeding
# ============================================================================

async def seed_questions(session: AsyncSession) -> list[Question]:
    """
    Seed initial question bank.
    
    Args:
        session: Database session
        
    Returns:
        List of created Question objects
    """
    from app.models.question import QuestionCategory, QuestionDifficulty
    
    questions_data = [
        {
            "text": "Tell me about yourself and your background.",
            "category": QuestionCategory.BEHAVIORAL.value,
            "difficulty": QuestionDifficulty.EASY.value,
            "expected_duration_seconds": 120,
            "tags": ["introduction", "background", "experience"],
            "ideal_answer_points": [
                "Brief professional background",
                "Relevant experience",
                "Current role and responsibilities",
                "Career goals",
            ],
            "is_active": True,
        },
        {
            "text": "Describe a challenging project you worked on and how you overcame obstacles.",
            "category": QuestionCategory.BEHAVIORAL.value,
            "difficulty": QuestionDifficulty.MEDIUM.value,
            "expected_duration_seconds": 180,
            "tags": ["problem-solving", "challenges", "teamwork"],
            "ideal_answer_points": [
                "Clear problem description",
                "Specific challenges faced",
                "Actions taken to resolve",
                "Results and learnings",
            ],
            "is_active": True,
        },
        {
            "text": "Explain the difference between REST and GraphQL APIs.",
            "category": QuestionCategory.TECHNICAL.value,
            "difficulty": QuestionDifficulty.MEDIUM.value,
            "expected_duration_seconds": 150,
            "tags": ["api", "rest", "graphql", "architecture"],
            "ideal_answer_points": [
                "REST: Resource-based, multiple endpoints",
                "GraphQL: Query language, single endpoint",
                "REST: Over-fetching/under-fetching issues",
                "GraphQL: Precise data fetching",
                "Use cases for each",
            ],
            "is_active": True,
        },
        {
            "text": "How would you design a URL shortening service like bit.ly?",
            "category": QuestionCategory.SYSTEM_DESIGN.value,
            "difficulty": QuestionDifficulty.HARD.value,
            "expected_duration_seconds": 300,
            "tags": ["system-design", "scalability", "databases"],
            "ideal_answer_points": [
                "Requirements gathering",
                "URL generation algorithm",
                "Database schema design",
                "Caching strategy",
                "Scalability considerations",
                "Analytics tracking",
            ],
            "is_active": True,
        },
        {
            "text": "What are your salary expectations for this role?",
            "category": QuestionCategory.SITUATIONAL.value,
            "difficulty": QuestionDifficulty.MEDIUM.value,
            "expected_duration_seconds": 90,
            "tags": ["compensation", "negotiation"],
            "ideal_answer_points": [
                "Research-based range",
                "Flexibility based on total package",
                "Focus on value and growth",
            ],
            "is_active": True,
        },
    ]
    
    questions = []
    for data in questions_data:
        data["ideal_answer_points"] = "\n".join(data["ideal_answer_points"])
        question = Question(**data)
        session.add(question)
        questions.append(question)
    
    await session.flush()
    
    logger.info(f"Seeded {len(questions)} questions")
    
    return questions


async def seed_test_user(session: AsyncSession) -> User:
    """
    Create a test user for development.
    
    Args:
        session: Database session
        
    Returns:
        Created User object
    """
    from app.core.security import hash_password
    
    # Check if test user already exists
    from sqlalchemy import select
    result = await session.execute(
        select(User).where(User.email == "test@example.com")
    )
    existing_user = result.scalar_one_or_none()
    
    if existing_user:
        logger.info("Test user already exists")
        return existing_user
    
    user = User(
        email="test@example.com",
        hashed_password=hash_password("TestPassword123!"),
        full_name="Test User",
        is_active=True,
        is_superuser=False,
    )
    
    session.add(user)
    await session.flush()
    
    logger.info(f"Created test user: {user.email}")
    
    return user


async def seed_admin_user(session: AsyncSession) -> User:
    """
    Create an admin user for development.
    
    Args:
        session: Database session
        
    Returns:
        Created User object
    """
    from app.core.security import hash_password
    
    # Check if admin user already exists
    from sqlalchemy import select
    result = await session.execute(
        select(User).where(User.email == "admin@example.com")
    )
    existing_user = result.scalar_one_or_none()
    
    if existing_user:
        logger.info("Admin user already exists")
        return existing_user
    
    user = User(
        email="admin@example.com",
        hashed_password=hash_password("AdminPassword123!"),
        full_name="Admin User",
        is_active=True,
        is_superuser=True,
    )
    
    session.add(user)
    await session.flush()
    
    logger.info(f"Created admin user: {user.email}")
    
    return user


async def seed_database() -> None:
    """
    Seed database with initial data.
    
    Creates:
    - Test users (regular and admin)
    - Initial question bank
    """
    if settings.is_production():
        logger.warning("Skipping database seeding in production")
        return
    
    logger.info("Starting database seeding...")
    
    async with get_session() as session:
        # Create users
        test_user = await seed_test_user(session)
        admin_user = await seed_admin_user(session)
        
        # Create questions
        questions = await seed_questions(session)
        
        await session.commit()
    
    logger.info("Database seeding complete")


# ============================================================================
# Database Verification
# ============================================================================

async def verify_database() -> dict:
    """
    Verify database setup and return status.
    
    Returns:
        Dictionary with verification results
    """
    status = {
        "connection": False,
        "tables_exist": False,
        "has_data": False,
        "details": {},
    }
    
    try:
        # Check connection
        async with get_session() as session:
            await session.execute(text("SELECT 1"))
            status["connection"] = True
            
            # Check if tables exist
            from sqlalchemy import inspect
            
            # Count records in each table
            counts = {}
            for model in [User, Question, Interview, Response, Feedback, AnalyticsEvent, Subscription]:
                from sqlalchemy import select, func
                result = await session.execute(
                    select(func.count()).select_from(model)
                )
                count = result.scalar()
                counts[model.__tablename__] = count
            
            status["tables_exist"] = True
            status["has_data"] = any(count > 0 for count in counts.values())
            status["details"] = counts
    
    except Exception as e:
        logger.error(f"Database verification failed: {e}")
        status["error"] = str(e)
    
    return status


async def get_database_info() -> dict:
    """
    Get database information and statistics.
    
    Returns:
        Dictionary with database info
    """
    info = {
        "url": settings.DATABASE_URL.split("@")[-1],  # Hide credentials
        "pool_size": settings.DATABASE_POOL_SIZE,
        "max_overflow": settings.DATABASE_MAX_OVERFLOW,
        "environment": settings.ENVIRONMENT,
    }
    
    # Add verification status
    verification = await verify_database()
    info.update(verification)
    
    return info


# ============================================================================
# Migration Helpers
# ============================================================================

async def check_migration_status() -> dict:
    """
    Check Alembic migration status.
    
    Returns:
        Dictionary with migration status
    """
    try:
        async with get_session() as session:
            # Check if alembic_version table exists
            result = await session.execute(
                text(
                    "SELECT version_num FROM alembic_version "
                    "ORDER BY version_num DESC LIMIT 1"
                )
            )
            current_version = result.scalar_one_or_none()
            
            return {
                "has_migrations": True,
                "current_version": current_version,
            }
    
    except Exception as e:
        logger.debug(f"Migration check failed: {e}")
        return {
            "has_migrations": False,
            "error": str(e),
        }


# ============================================================================
# Initialization Functions
# ============================================================================

async def init_database(
    create_tables_if_missing: bool = False,
    seed_data: bool = False,
) -> None:
    """
    Initialize database for application startup.
    
    Args:
        create_tables_if_missing: Create tables if they don't exist (dev only)
        seed_data: Seed initial data (dev only)
    """
    logger.info("Initializing database...")
    
    # Verify database connection
    verification = await verify_database()
    
    if not verification["connection"]:
        raise RuntimeError("Failed to connect to database")
    
    logger.info("Database connection verified")
    
    # Create tables if requested (dev only)
    if create_tables_if_missing and not verification["tables_exist"]:
        if settings.is_production():
            raise RuntimeError(
                "Cannot create tables in production. Use Alembic migrations."
            )
        logger.warning("Creating database tables...")
        await create_tables()
    
    # Seed data if requested (dev only)
    if seed_data and not verification["has_data"]:
        await seed_database()
    
    # Log database info
    info = await get_database_info()
    logger.info(f"Database initialized: {info}")


async def cleanup_database() -> None:
    """
    Cleanup database connections on shutdown.
    """
    from app.db.session import close_db
    
    logger.info("Cleaning up database connections...")
    await close_db()
    logger.info("Database cleanup complete")
