"""Migration tests, run against the PostgreSQL test database."""

import asyncio

import pytest
from alembic import command
from sqlalchemy import inspect, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import create_async_engine

from app.db.base import Base
from app.models import Interview, User
from tests.conftest import TEST_DATABASE_URL

TABLES = {table.name for table in Base.metadata.sorted_tables}


def read_schema(read):
    """Run a function against a schema inspector."""

    async def run():
        engine = create_async_engine(TEST_DATABASE_URL)
        async with engine.connect() as conn:
            result = await conn.run_sync(lambda sync_conn: read(inspect(sync_conn)))
        await engine.dispose()
        return result

    return asyncio.run(run())


def test_migration_up_down(database, alembic_config):
    assert TABLES <= set(read_schema(lambda i: i.get_table_names()))
    command.downgrade(alembic_config, "base")
    try:
        assert set(read_schema(lambda i: i.get_table_names())) == {"alembic_version"}
    finally:
        command.upgrade(alembic_config, "head")
    assert TABLES <= set(read_schema(lambda i: i.get_table_names()))


def test_columns_match_models(database):
    """The migrations must create exactly the columns the models use."""
    for table in Base.metadata.sorted_tables:
        columns = read_schema(lambda i, name=table.name: i.get_columns(name))
        actual = {c["name"]: c["nullable"] for c in columns}
        assert actual == {c.name: c.nullable for c in table.columns}, table.name


def test_foreign_key_constraints(database):
    def targets(table):
        keys = read_schema(lambda i: i.get_foreign_keys(table))
        return {key["referred_table"] for key in keys}

    assert targets("interviews") == {"users"}
    assert targets("questions") == {"interviews"}
    assert targets("responses") == {"interviews", "questions"}
    assert targets("feedback") == {"responses"}


def test_indexes_created(database):
    def indexed(table):
        return {c for i in read_schema(lambda s: s.get_indexes(table)) for c in i["column_names"]}

    assert "email" in indexed("users")
    assert "user_id" in indexed("interviews")
    assert {"category", "difficulty"} <= indexed("questions")


async def _user(session) -> User:
    user = User(email="a@example.com", hashed_password="x", full_name="A")
    session.add(user)
    await session.commit()
    return user


async def test_check_constraints(db_session):
    user = await _user(db_session)
    db_session.add(Interview(user_id=user.id, title="T", difficulty_level=15))
    with pytest.raises(IntegrityError, match="check_difficulty_range"):
        await db_session.commit()


async def test_cascade_delete_constraints(db_session):
    user = await _user(db_session)
    db_session.add(Interview(user_id=user.id, title="T"))
    await db_session.commit()
    await db_session.execute(text("DELETE FROM users"))
    assert await db_session.scalar(text("SELECT COUNT(*) FROM interviews")) == 0


async def test_unique_constraints(db_session):
    await _user(db_session)
    with pytest.raises(IntegrityError):
        await _user(db_session)
