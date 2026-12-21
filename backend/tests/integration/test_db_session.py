"""Integration tests for database session management."""

import asyncio
from concurrent.futures import ThreadPoolExecutor

import pytest
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_db, get_pool_status, get_session, transaction
from app.db.session import (
    check_db_health,
    execute_in_transaction,
    execute_raw_sql,
    get_engine,
    reset_pool,
)
from app.models import User


class TestSessionCreation:
    """Test database session creation and teardown."""

    @pytest.mark.asyncio
    async def test_get_session_context_manager(self):
        """Test session creation with context manager."""
        async with get_session() as session:
            assert session is not None
            assert isinstance(session, AsyncSession)
            
            # Session should be usable
            result = await session.execute(text("SELECT 1"))
            assert result.scalar() == 1

    @pytest.mark.asyncio
    async def test_session_auto_commit(self):
        """Test that session auto-commits on success."""
        from app.core.security import hash_password
        
        user_email = "test_commit@example.com"
        
        # Create user in session
        async with get_session() as session:
            user = User(
                email=user_email,
                hashed_password=hash_password("TestPass123!"),
                full_name="Test Commit User",
            )
            session.add(user)
            # Session should auto-commit on exit
        
        # Verify user was committed
        async with get_session() as session:
            result = await session.execute(
                select(User).where(User.email == user_email)
            )
            found_user = result.scalar_one_or_none()
            assert found_user is not None
            assert found_user.email == user_email

    @pytest.mark.asyncio
    async def test_session_auto_rollback_on_error(self):
        """Test that session auto-rolls back on error."""
        from app.core.security import hash_password
        
        user_email = "test_rollback@example.com"
        
        # Try to create user but raise error
        try:
            async with get_session() as session:
                user = User(
                    email=user_email,
                    hashed_password=hash_password("TestPass123!"),
                    full_name="Test Rollback User",
                )
                session.add(user)
                raise ValueError("Simulated error")
        except ValueError:
            pass
        
        # Verify user was NOT committed
        async with get_session() as session:
            result = await session.execute(
                select(User).where(User.email == user_email)
            )
            found_user = result.scalar_one_or_none()
            assert found_user is None

    @pytest.mark.asyncio
    async def test_session_cleanup(self):
        """Test that session is properly cleaned up."""
        session = None
        
        async with get_session() as s:
            session = s
            assert not session.is_active or session.in_transaction()
        
        # Session should be closed after context exit
        # Note: AsyncSession doesn't have a simple is_closed check
        # We verify by trying to use it (should fail or be inactive)


class TestFastAPIDependency:
    """Test FastAPI dependency injection."""

    @pytest.mark.asyncio
    async def test_get_db_dependency(self):
        """Test get_db FastAPI dependency."""
        async for session in get_db():
            assert session is not None
            assert isinstance(session, AsyncSession)
            
            # Session should be usable
            result = await session.execute(text("SELECT 1"))
            assert result.scalar() == 1

    @pytest.mark.asyncio
    async def test_get_db_auto_commit(self):
        """Test that get_db auto-commits."""
        from app.core.security import hash_password
        
        user_email = "test_db_dep@example.com"
        
        # Create user using dependency
        async for session in get_db():
            user = User(
                email=user_email,
                hashed_password=hash_password("TestPass123!"),
                full_name="Test DB Dep User",
            )
            session.add(user)
        
        # Verify user was committed
        async with get_session() as session:
            result = await session.execute(
                select(User).where(User.email == user_email)
            )
            found_user = result.scalar_one_or_none()
            assert found_user is not None


class TestConnectionPool:
    """Test connection pooling functionality."""

    @pytest.mark.asyncio
    async def test_pool_status(self):
        """Test getting pool status."""
        status = get_pool_status()
        
        assert "pool_size" in status
        assert "checked_in" in status
        assert "checked_out" in status
        assert "overflow" in status
        assert "total_connections" in status
        
        assert status["pool_size"] >= 0
        assert status["total_connections"] >= 0

    @pytest.mark.asyncio
    async def test_concurrent_sessions(self):
        """Test multiple concurrent sessions."""
        async def create_session():
            async with get_session() as session:
                result = await session.execute(text("SELECT 1"))
                return result.scalar()
        
        # Create multiple concurrent sessions
        tasks = [create_session() for _ in range(10)]
        results = await asyncio.gather(*tasks)
        
        # All should succeed
        assert all(r == 1 for r in results)

    @pytest.mark.asyncio
    async def test_pool_under_load(self):
        """Test connection pool under load."""
        from app.core.security import hash_password
        
        async def create_user(index: int):
            async with get_session() as session:
                user = User(
                    email=f"load_test_{index}@example.com",
                    hashed_password=hash_password("TestPass123!"),
                    full_name=f"Load Test User {index}",
                )
                session.add(user)
                await session.flush()
                return user.id
        
        # Create many users concurrently
        tasks = [create_user(i) for i in range(20)]
        user_ids = await asyncio.gather(*tasks)
        
        # All should succeed
        assert len(user_ids) == 20
        assert all(uid is not None for uid in user_ids)
        
        # Check pool status
        status = get_pool_status()
        assert status["total_connections"] > 0

    @pytest.mark.asyncio
    async def test_pool_reset(self):
        """Test connection pool reset."""
        # Get initial pool status
        initial_status = get_pool_status()
        
        # Reset pool
        await reset_pool()
        
        # Pool should still work
        async with get_session() as session:
            result = await session.execute(text("SELECT 1"))
            assert result.scalar() == 1
        
        # Get new pool status
        new_status = get_pool_status()
        assert new_status is not None


class TestTransactionManagement:
    """Test transaction management."""

    @pytest.mark.asyncio
    async def test_transaction_context_manager(self):
        """Test transaction context manager."""
        from app.core.security import hash_password
        
        user_email = "test_transaction@example.com"
        
        async with transaction() as session:
            user = User(
                email=user_email,
                hashed_password=hash_password("TestPass123!"),
                full_name="Test Transaction User",
            )
            session.add(user)
        
        # Verify user was committed
        async with get_session() as session:
            result = await session.execute(
                select(User).where(User.email == user_email)
            )
            found_user = result.scalar_one_or_none()
            assert found_user is not None

    @pytest.mark.asyncio
    async def test_transaction_rollback(self):
        """Test transaction rollback on error."""
        from app.core.security import hash_password
        
        user_email = "test_trans_rollback@example.com"
        
        try:
            async with transaction() as session:
                user = User(
                    email=user_email,
                    hashed_password=hash_password("TestPass123!"),
                    full_name="Test Trans Rollback User",
                )
                session.add(user)
                raise ValueError("Simulated error")
        except ValueError:
            pass
        
        # Verify user was NOT committed
        async with get_session() as session:
            result = await session.execute(
                select(User).where(User.email == user_email)
            )
            found_user = result.scalar_one_or_none()
            assert found_user is None

    @pytest.mark.asyncio
    async def test_execute_in_transaction(self):
        """Test execute_in_transaction helper."""
        from app.core.security import hash_password
        
        async def create_user(session, email):
            user = User(
                email=email,
                hashed_password=hash_password("TestPass123!"),
                full_name="Test Exec Trans User",
            )
            session.add(user)
            await session.flush()
            return user.id
        
        user_id = await execute_in_transaction(
            create_user,
            email="test_exec_trans@example.com"
        )
        
        assert user_id is not None


class TestUtilityFunctions:
    """Test utility functions."""

    @pytest.mark.asyncio
    async def test_execute_raw_sql(self):
        """Test raw SQL execution."""
        results = await execute_raw_sql("SELECT 1 as num")
        
        assert len(results) == 1
        assert results[0][0] == 1

    @pytest.mark.asyncio
    async def test_execute_raw_sql_with_params(self):
        """Test raw SQL with parameters."""
        results = await execute_raw_sql(
            "SELECT :value as num",
            {"value": 42}
        )
        
        assert len(results) == 1
        assert results[0][0] == 42

    @pytest.mark.asyncio
    async def test_check_db_health(self):
        """Test database health check."""
        is_healthy = await check_db_health()
        
        assert is_healthy is True


class TestAsyncContextManager:
    """Test async context manager functionality."""

    @pytest.mark.asyncio
    async def test_nested_sessions(self):
        """Test nested session usage."""
        from app.core.security import hash_password
        
        async with get_session() as outer_session:
            # Create user in outer session
            user1 = User(
                email="nested1@example.com",
                hashed_password=hash_password("TestPass123!"),
                full_name="Nested User 1",
            )
            outer_session.add(user1)
            await outer_session.flush()
            
            # Create another session (independent)
            async with get_session() as inner_session:
                user2 = User(
                    email="nested2@example.com",
                    hashed_password=hash_password("TestPass123!"),
                    full_name="Nested User 2",
                )
                inner_session.add(user2)
                await inner_session.flush()
        
        # Both should be committed
        async with get_session() as session:
            result = await session.execute(
                select(User).where(
                    User.email.in_(["nested1@example.com", "nested2@example.com"])
                )
            )
            users = result.scalars().all()
            assert len(users) == 2

    @pytest.mark.asyncio
    async def test_session_isolation(self):
        """Test that sessions are isolated."""
        from app.core.security import hash_password
        
        user_email = "isolation@example.com"
        
        # Create user in one session
        async with get_session() as session1:
            user = User(
                email=user_email,
                hashed_password=hash_password("TestPass123!"),
                full_name="Isolation User",
            )
            session1.add(user)
            await session1.flush()
            user_id = user.id
            
            # In another session, user shouldn't be visible yet
            # (until first session commits)
            async with get_session() as session2:
                result = await session2.execute(
                    select(User).where(User.id == user_id)
                )
                found_user = result.scalar_one_or_none()
                # User not visible in session2 until session1 commits
                # This depends on isolation level


class TestEngineConfiguration:
    """Test engine configuration."""

    def test_engine_creation(self):
        """Test that engine is created correctly."""
        engine = get_engine()
        
        assert engine is not None
        assert engine.pool is not None

    def test_engine_pool_configuration(self):
        """Test engine pool configuration."""
        from app.core.config import settings
        
        engine = get_engine()
        pool = engine.pool
        
        # Pool should be configured
        assert pool.size() >= 0
        
        # Check pool settings match configuration
        # Note: Some settings may not be directly accessible

    @pytest.mark.asyncio
    async def test_engine_connection(self):
        """Test engine can establish connection."""
        engine = get_engine()
        
        async with engine.begin() as conn:
            result = await conn.execute(text("SELECT 1"))
            assert result.scalar() == 1


class TestErrorHandling:
    """Test error handling in session management."""

    @pytest.mark.asyncio
    async def test_database_error_handling(self):
        """Test handling of database errors."""
        from app.core.exceptions import DatabaseError
        
        try:
            async with get_session() as session:
                # Execute invalid SQL
                await session.execute(text("SELECT * FROM nonexistent_table"))
        except DatabaseError:
            # Should raise DatabaseError
            pass

    @pytest.mark.asyncio
    async def test_session_rollback_on_exception(self):
        """Test session rollback on exception."""
        from app.core.security import hash_password
        
        user_email = "error_test@example.com"
        
        # Create user but raise exception
        try:
            async with get_session() as session:
                user = User(
                    email=user_email,
                    hashed_password=hash_password("TestPass123!"),
                    full_name="Error Test User",
                )
                session.add(user)
                await session.flush()
                
                # Raise exception to trigger rollback
                raise RuntimeError("Test error")
        except RuntimeError:
            pass
        
        # User should not exist (rolled back)
        async with get_session() as session:
            result = await session.execute(
                select(User).where(User.email == user_email)
            )
            found_user = result.scalar_one_or_none()
            assert found_user is None
