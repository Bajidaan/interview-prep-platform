"""Integration tests for Alembic migrations."""

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import inspect, text
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker

from app.db.base import Base


class TestMigrations:
    """Test Alembic migrations."""

    @pytest.mark.asyncio
    async def test_migration_up_down(self):
        """Test migration upgrade and downgrade."""
        # Create test database
        test_db_url = "sqlite+aiosqlite:///:memory:"
        engine = create_async_engine(test_db_url, echo=False)

        # Configure Alembic
        alembic_cfg = Config("alembic/alembic.ini")
        alembic_cfg.set_main_option("sqlalchemy.url", test_db_url.replace("+aiosqlite", ""))

        # Run upgrade
        command.upgrade(alembic_cfg, "head")

        # Verify tables exist
        async with engine.begin() as conn:
            def check_tables(connection):
                inspector = inspect(connection)
                tables = inspector.get_table_names()
                
                expected_tables = [
                    "users",
                    "interviews",
                    "questions",
                    "responses",
                    "feedback",
                    "analytics_events",
                    "subscriptions",
                    "alembic_version",
                ]
                
                for table in expected_tables:
                    assert table in tables, f"Table {table} not found"
                
                return True

            result = await conn.run_sync(check_tables)
            assert result is True

        # Run downgrade
        command.downgrade(alembic_cfg, "base")

        # Verify tables are removed (except alembic_version)
        async with engine.begin() as conn:
            def check_downgrade(connection):
                inspector = inspect(connection)
                tables = inspector.get_table_names()
                
                # Only alembic_version should remain
                assert len([t for t in tables if t != "alembic_version"]) == 0
                return True

            result = await conn.run_sync(check_downgrade)
            assert result is True

        await engine.dispose()

    @pytest.mark.asyncio
    async def test_foreign_key_constraints(self):
        """Test that foreign key constraints are properly created."""
        test_db_url = "sqlite+aiosqlite:///:memory:"
        engine = create_async_engine(test_db_url, echo=False)

        # Create all tables
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

        async with engine.begin() as conn:
            def check_fks(connection):
                inspector = inspect(connection)
                
                # Check interviews table has FK to users
                fks = inspector.get_foreign_keys("interviews")
                assert len(fks) > 0
                assert any(fk["referred_table"] == "users" for fk in fks)
                
                # Check responses table has FKs to interviews and questions
                fks = inspector.get_foreign_keys("responses")
                assert len(fks) >= 2
                referred_tables = [fk["referred_table"] for fk in fks]
                assert "interviews" in referred_tables
                assert "questions" in referred_tables
                
                # Check feedback table has FK to responses
                fks = inspector.get_foreign_keys("feedback")
                assert len(fks) > 0
                assert any(fk["referred_table"] == "responses" for fk in fks)
                
                return True

            result = await conn.run_sync(check_fks)
            assert result is True

        await engine.dispose()

    @pytest.mark.asyncio
    async def test_indexes_created(self):
        """Test that indexes are properly created."""
        test_db_url = "sqlite+aiosqlite:///:memory:"
        engine = create_async_engine(test_db_url, echo=False)

        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

        async with engine.begin() as conn:
            def check_indexes(connection):
                inspector = inspect(connection)
                
                # Check users table has email index
                indexes = inspector.get_indexes("users")
                index_columns = [idx["column_names"] for idx in indexes]
                assert any("email" in cols for cols in index_columns)
                
                # Check interviews table has user_id index
                indexes = inspector.get_indexes("interviews")
                index_columns = [idx["column_names"] for idx in indexes]
                assert any("user_id" in cols for cols in index_columns)
                
                # Check questions table has category and difficulty indexes
                indexes = inspector.get_indexes("questions")
                index_columns = [idx["column_names"] for idx in indexes]
                assert any("category" in cols for cols in index_columns)
                assert any("difficulty" in cols for cols in index_columns)
                
                return True

            result = await conn.run_sync(check_indexes)
            assert result is True

        await engine.dispose()

    @pytest.mark.asyncio
    async def test_check_constraints(self):
        """Test that check constraints are enforced."""
        test_db_url = "sqlite+aiosqlite:///:memory:"
        engine = create_async_engine(test_db_url, echo=False)

        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

        # Test interview difficulty constraint
        async_session = async_sessionmaker(engine, expire_on_commit=False)
        async with async_session() as session:
            # Insert user first
            await session.execute(
                text(
                    "INSERT INTO users (id, email, hashed_password, full_name, is_active, is_superuser) "
                    "VALUES ('11111111-1111-1111-1111-111111111111', 'test@example.com', 'hash', 'Test', 1, 0)"
                )
            )
            await session.commit()

            # Try to insert interview with invalid difficulty
            with pytest.raises(Exception):  # Will raise IntegrityError or similar
                await session.execute(
                    text(
                        "INSERT INTO interviews (id, user_id, title, interview_type, status, difficulty_level, total_duration_seconds) "
                        "VALUES ('22222222-2222-2222-2222-222222222222', '11111111-1111-1111-1111-111111111111', "
                        "'Test', 'technical', 'scheduled', 15, 0)"  # difficulty_level 15 is invalid
                    )
                )
                await session.commit()

        await engine.dispose()

    @pytest.mark.asyncio
    async def test_cascade_delete_constraints(self):
        """Test that cascade deletes work properly."""
        test_db_url = "sqlite+aiosqlite:///:memory:"
        engine = create_async_engine(test_db_url, echo=False)

        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

        async_session = async_sessionmaker(engine, expire_on_commit=False)
        async with async_session() as session:
            # Insert user
            user_id = "33333333-3333-3333-3333-333333333333"
            await session.execute(
                text(
                    f"INSERT INTO users (id, email, hashed_password, full_name, is_active, is_superuser) "
                    f"VALUES ('{user_id}', 'cascade@example.com', 'hash', 'Cascade Test', 1, 0)"
                )
            )
            
            # Insert interview
            interview_id = "44444444-4444-4444-4444-444444444444"
            await session.execute(
                text(
                    f"INSERT INTO interviews (id, user_id, title, interview_type, status, difficulty_level, total_duration_seconds) "
                    f"VALUES ('{interview_id}', '{user_id}', 'Test', 'technical', 'scheduled', 5, 0)"
                )
            )
            await session.commit()

            # Verify interview exists
            result = await session.execute(
                text(f"SELECT COUNT(*) FROM interviews WHERE id = '{interview_id}'")
            )
            count = result.scalar()
            assert count == 1

            # Delete user
            await session.execute(text(f"DELETE FROM users WHERE id = '{user_id}'"))
            await session.commit()

            # Verify interview is also deleted (cascade)
            result = await session.execute(
                text(f"SELECT COUNT(*) FROM interviews WHERE id = '{interview_id}'")
            )
            count = result.scalar()
            assert count == 0

        await engine.dispose()

    @pytest.mark.asyncio
    async def test_unique_constraints(self):
        """Test that unique constraints are enforced."""
        test_db_url = "sqlite+aiosqlite:///:memory:"
        engine = create_async_engine(test_db_url, echo=False)

        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

        async_session = async_sessionmaker(engine, expire_on_commit=False)
        async with async_session() as session:
            # Insert first user
            await session.execute(
                text(
                    "INSERT INTO users (id, email, hashed_password, full_name, is_active, is_superuser) "
                    "VALUES ('55555555-5555-5555-5555-555555555555', 'unique@example.com', 'hash', 'User 1', 1, 0)"
                )
            )
            await session.commit()

            # Try to insert second user with same email
            with pytest.raises(Exception):  # Will raise IntegrityError
                await session.execute(
                    text(
                        "INSERT INTO users (id, email, hashed_password, full_name, is_active, is_superuser) "
                        "VALUES ('66666666-6666-6666-6666-666666666666', 'unique@example.com', 'hash', 'User 2', 1, 0)"
                    )
                )
                await session.commit()

        await engine.dispose()
