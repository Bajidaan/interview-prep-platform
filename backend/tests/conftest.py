"""Shared fixtures. Every test, and the app itself, uses the test database only."""

import asyncio
import os
from collections.abc import AsyncGenerator, Generator
from pathlib import Path

TEST_DATABASE_URL = os.environ.get(
    "TEST_DATABASE_URL",
    "postgresql+asyncpg://postgres:0000@localhost:5432/interview_prep_test",
)
if not TEST_DATABASE_URL.split("?")[0].endswith("_test"):
    raise RuntimeError("Tests erase their database, so its name must end in '_test'")

# Set before the app is imported: settings are read once, and Alembic uses them too.
os.environ["DATABASE_URL"] = TEST_DATABASE_URL
# Never call a real, paid AI from tests, even if .env has a key.
os.environ.update(DEFAULT_LLM_PROVIDER="fake", OPENAI_API_KEY="", ANTHROPIC_API_KEY="")

import pytest  # noqa: E402
import pytest_asyncio  # noqa: E402
from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from httpx import ASGITransport, AsyncClient  # noqa: E402
from sqlalchemy import text  # noqa: E402
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine  # noqa: E402

import app.models  # noqa: E402, F401
from app.core.config import settings  # noqa: E402
from app.db.base import Base  # noqa: E402
from app.db.session import get_session_factory  # noqa: E402
from app.main import app as fastapi_app  # noqa: E402

settings.BCRYPT_ROUNDS = 4  # the minimum, to keep tests fast
settings.RATE_LIMIT_ENABLED = False  # every test has the same IP address; test_limits turns it on

BACKEND_DIR = Path(__file__).parent.parent


async def _drop_everything() -> None:
    engine = create_async_engine(TEST_DATABASE_URL)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.execute(text("DROP TABLE IF EXISTS alembic_version"))
    await engine.dispose()


@pytest.fixture(scope="session")
def alembic_config() -> Config:
    """Alembic config, checked to point at the test database."""
    assert settings.DATABASE_URL == TEST_DATABASE_URL
    config = Config(str(BACKEND_DIR / "alembic.ini"))
    config.set_main_option("script_location", str(BACKEND_DIR / "alembic"))
    return config


@pytest.fixture(scope="session")
def database(alembic_config: Config) -> Generator[None, None, None]:
    """Build the schema once, using the real migrations."""
    asyncio.run(_drop_everything())
    command.upgrade(alembic_config, "head")
    yield
    asyncio.run(_drop_everything())


@pytest_asyncio.fixture
async def clean_db(database: None) -> AsyncGenerator[None, None]:
    """Empty every table after the test."""
    yield
    tables = ", ".join(table.name for table in Base.metadata.sorted_tables)
    async with get_session_factory()() as session:
        await session.execute(text(f"TRUNCATE {tables} CASCADE"))
        await session.commit()


@pytest_asyncio.fixture
async def db_session(clean_db: None) -> AsyncGenerator[AsyncSession, None]:
    """Database session for arranging and checking data."""
    async with get_session_factory()() as session:
        yield session


@pytest_asyncio.fixture
async def client(clean_db: None) -> AsyncGenerator[AsyncClient, None]:
    """HTTP client for the real app: nothing is mocked or overridden."""
    transport = ASGITransport(app=fastapi_app)
    async with AsyncClient(transport=transport, base_url="http://test") as http:
        yield http
