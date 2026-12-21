"""Usage limits: real app and database, scripted AI."""

import asyncio

import pytest
from sqlalchemy import func, select, text

from app.api.v1.auth import limit_logins, limit_sign_ups
from app.core.config import settings
from app.core.exceptions import ConfigurationError
from app.core.rate_limit import RateLimit
from app.main import app
from app.models import AIUsage, Interview
from app.services.ai.base import LLMError
from tests.integration.test_api import API, PASSWORD, auth, register
from tests.integration.test_interview_flow import (  # noqa: F401
    JOB,
    answer,
    complete,
    start,
    use_provider,
)


@pytest.fixture
def limits(monkeypatch):
    def use(per_user=2, everyone=100):
        monkeypatch.setattr(settings, "INTERVIEWS_PER_USER_PER_DAY", per_user)
        monkeypatch.setattr(settings, "AI_JOBS_PER_DAY", everyone)

    use()
    return use


async def create(client, headers):
    return await client.post(f"{API}/interviews", headers=headers, json=JOB)


async def allowance(client, headers):
    return (await client.get(f"{API}/interviews/allowance", headers=headers)).json()


async def age_usage(db_session, hours):
    await db_session.execute(
        text(f"UPDATE ai_usage SET created_at = created_at - interval '{hours} hours'")
    )
    await db_session.commit()


async def test_interviews_per_user(client, db_session, limits):
    headers = auth(await register(client))
    assert await allowance(client, headers) == {"remaining": 2, "reason": None}
    assert (await create(client, headers)).status_code == 201
    assert (await allowance(client, headers))["remaining"] == 1
    await age_usage(db_session, 20)
    assert (await create(client, headers)).status_code == 201

    refused = await create(client, headers)
    assert refused.status_code == 429
    message = refused.json()["detail"]
    assert message == "You can set up 2 interviews in 24 hours. You can try again in about 4 hours."
    assert 3 * 3600 < int(refused.headers["Retry-After"]) <= 4 * 3600
    assert await allowance(client, headers) == {"remaining": 0, "reason": message}

    other = auth(await register(client, "eve@example.com"))
    assert (await create(client, other)).status_code == 201
    await age_usage(db_session, 5)
    assert (await allowance(client, headers))["remaining"] == 1
    assert (await create(client, headers)).status_code == 201


async def test_deleting_does_not_give_more(client, db_session, limits):
    limits(per_user=1)
    headers, interview = await start(client)
    await client.delete(f"{API}/interviews/{interview['id']}", headers=headers)
    assert (await create(client, headers)).status_code == 429
    # Usage also outlives the account, for the site-wide limit
    await db_session.execute(text("DELETE FROM users"))
    assert await db_session.scalar(select(func.count()).select_from(AIUsage)) == 1


async def test_two_requests_cannot_share_the_last_place(client, db_session, limits):
    limits(per_user=1)
    headers = auth(await register(client))
    results = await asyncio.gather(*(create(client, headers) for _ in range(5)))
    assert sorted(r.status_code for r in results) == [201, 429, 429, 429, 429]
    assert await db_session.scalar(select(func.count()).select_from(Interview)) == 1


async def test_failures_do_not_count_but_are_not_endless(client, limits, use_provider):  # noqa: F811
    limits(per_user=1)
    headers = auth(await register(client))
    provider = use_provider(LLMError("down"), LLMError("down"), LLMError("down"))
    for _ in range(3):
        assert (await create(client, headers)).status_code == 503
    refused = await create(client, headers)
    assert refused.status_code == 429
    assert refused.json()["detail"].startswith("Too many attempts today.")
    assert len(provider.prompts) == 3


async def test_a_failure_gives_the_interview_back(client, limits, use_provider):  # noqa: F811
    limits(per_user=1)
    headers = auth(await register(client))
    use_provider(LLMError("down"))
    assert (await create(client, headers)).status_code == 503
    assert (await allowance(client, headers))["remaining"] == 1
    assert (await create(client, headers)).status_code == 201


async def test_site_wide_limit(client, limits, use_provider):  # noqa: F811
    provider = use_provider()
    limits(everyone=1)
    headers, interview = await start(client)
    other = auth(await register(client, "eve@example.com"))
    refused = await create(client, other)
    assert refused.status_code == 429
    assert "Everyone's interviews" in refused.json()["detail"]

    # An interview that was started can still be scored: scoring has its own count
    await answer(client, headers, interview, 1)
    assert (await complete(client, headers, interview)).status_code == 200
    assert len(provider.prompts) == 2


async def test_refused_scoring_keeps_the_interview_open(client, limits, use_provider):  # noqa: F811
    provider = use_provider()
    headers, interview = await start(client)
    await answer(client, headers, interview, 1)
    limits(everyone=0)
    assert (await complete(client, headers, interview)).status_code == 429
    assert len(provider.prompts) == 1
    limits(everyone=1)
    assert (await answer(client, headers, interview, 2)).status_code == 200
    assert (await complete(client, headers, interview)).status_code == 200


async def test_logins_and_sign_ups_are_slowed_down(client, monkeypatch):
    await register(client)
    monkeypatch.setattr(settings, "RATE_LIMIT_ENABLED", True)
    for limit in (limit_logins, limit_sign_ups):
        monkeypatch.setattr(limit, "requests", {})
    wrong = {"email": "ada@example.com", "password": "Wrong123!"}
    codes = [
        (await client.post(f"{API}/auth/login", json=wrong)).status_code for _ in range(11)
    ]
    assert codes == [401] * 10 + [429]
    for number in range(10):
        await register(client, f"user{number}@example.com")
    body = {"email": "last@example.com", "password": PASSWORD, "password_confirm": PASSWORD}
    refused = await client.post(f"{API}/auth/register", json=body)
    assert refused.status_code == 429
    assert "Retry-After" in refused.headers


async def test_rate_limit_forgets_quiet_addresses(monkeypatch):
    class FakeRequest:
        def __init__(self, host):
            self.client = type("Client", (), {"host": host})

    monkeypatch.setattr(settings, "RATE_LIMIT_ENABLED", True)
    now = 1000.0
    monkeypatch.setattr("app.core.rate_limit.time.monotonic", lambda: now)
    limit = RateLimit(times=1, seconds=60)
    await limit(FakeRequest("1.1.1.1"))
    now += 61
    await limit(FakeRequest("2.2.2.2"))
    assert list(limit.requests) == ["2.2.2.2"]


async def test_production_refuses_unsafe_settings(database, monkeypatch):
    monkeypatch.setattr(settings, "ENVIRONMENT", "production")
    with pytest.raises(ConfigurationError, match="not fake"):
        async with app.router.lifespan_context(app):
            pass
