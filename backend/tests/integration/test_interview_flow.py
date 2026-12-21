"""The interview from start to finish: real app and database, scripted AI."""

import asyncio
from uuid import uuid4

import pytest
from sqlalchemy import func, select, text

from app.db.session import get_engine
from app.main import app
from app.models import Feedback, Interview, Question, Response
from app.services.ai import get_llm_provider
from app.services.ai.base import LLMError, LLMOutputError
from app.services.ai.fake_provider import FakeProvider
from app.services.ai.interviewer import EvaluationSet
from tests.integration.test_api import API, auth, register

JOB = {
    "target_role": "Backend Developer",
    "target_company": "Acme",
    "job_description": "Python and PostgreSQL",
}


class ScriptedProvider(FakeProvider):
    """The fake AI, with failures to raise first and a record of the prompts."""

    def __init__(self, *failures):
        self.failures = list(failures)
        self.prompts = []
        self.connections_in_use = []
        self.called = asyncio.Event()
        self.may_answer = asyncio.Event()
        self.may_answer.set()

    async def generate(self, system, user, schema):
        self.prompts.append(user)
        self.connections_in_use.append(get_engine().pool.checkedout())
        self.called.set()
        await self.may_answer.wait()
        result = await super().generate(system, user, schema)
        if self.failures:
            failure = self.failures.pop(0)
            if isinstance(failure, Exception):
                raise failure
            return failure(result)
        return result


@pytest.fixture
def use_provider():
    def use(*failures) -> ScriptedProvider:
        provider = ScriptedProvider(*failures)
        app.dependency_overrides[get_llm_provider] = lambda: provider
        return provider

    yield use
    app.dependency_overrides.clear()


async def start(client, email="ada@example.com", **changes):
    headers = auth(await register(client, email))
    response = await client.post(f"{API}/interviews", headers=headers, json={**JOB, **changes})
    assert response.status_code == 201, response.text
    return headers, response.json()


async def answer(client, headers, interview, number, words=60, **extra):
    question = interview["questions"][number - 1]
    return await client.put(
        f"{API}/interviews/{interview['id']}/questions/{question['id']}/answer",
        headers=headers,
        json={"answer": "word " * words, **extra},
    )


async def complete(client, headers, interview):
    return await client.post(f"{API}/interviews/{interview['id']}/complete", headers=headers)


async def test_whole_interview(client, use_provider):
    provider = use_provider()
    headers, interview = await start(client)
    assert interview["title"] == "Backend Developer at Acme"
    assert interview["status"] == "scheduled"
    assert [q["number"] for q in interview["questions"]] == [1, 2, 3, 4, 5]
    assert all(q["key_points"] is None for q in interview["questions"])
    assert "Python and PostgreSQL" in provider.prompts[0]

    for number in range(1, 5):
        saved = await answer(client, headers, interview, number, 80, duration_seconds=30)
        assert saved.status_code == 200, saved.text
    saved = await answer(client, headers, interview, 4, 40, duration_seconds=10)  # replaced
    assert saved.json()["status"] == "in_progress"
    assert saved.json()["started_at"]

    result = await complete(client, headers, interview)
    assert result.status_code == 200, result.text
    body = result.json()
    assert body["status"] == "completed"
    assert body["overall_score"] == (80 + 80 + 80 + 40 + 0) / 5  # the skipped one counts as 0
    assert body["total_duration_seconds"] == 100
    assert body["questions"][0]["feedback"]["llm_provider"] == "fake:sample"
    assert body["questions"][0]["feedback"]["example_answer"]
    assert body["questions"][0]["key_points"][0] == "A specific example"
    assert body["questions"][4]["feedback"] is None

    # Asking again shows the same result without paying for the AI again
    assert (await complete(client, headers, interview)).json() == body
    fetched = await client.get(f"{API}/interviews/{interview['id']}", headers=headers)
    assert fetched.json() == body
    assert len(provider.prompts) == 2
    history = (await client.get(f"{API}/interviews", headers=headers)).json()
    assert [i["overall_score"] for i in history] == [56]

    late = await answer(client, headers, interview, 5)
    assert late.status_code == 400
    assert provider.connections_in_use == [0, 0]


async def test_fake_provider_setting_works_without_overrides(client):
    _, interview = await start(client, job_description=None, target_company=None)
    assert interview["title"] == "Backend Developer"
    assert interview["questions"][0]["text"].startswith("[Sample question 1]")


async def test_failed_question_writing_saves_nothing(client, db_session, use_provider):
    use_provider(LLMError("secret upstream detail"))
    headers = auth(await register(client))
    response = await client.post(f"{API}/interviews", headers=headers, json=JOB)
    assert response.status_code == 503
    assert "secret" not in response.text
    assert await db_session.scalar(select(func.count()).select_from(Interview)) == 0


async def test_too_few_questions_is_retried(client, use_provider):
    provider = use_provider(lambda r: r.model_copy(update={"questions": r.questions[:3]}))
    _, interview = await start(client)
    assert len(interview["questions"]) == 5
    assert len(provider.prompts) == 2


async def test_failed_scoring_can_be_repeated(client, use_provider):
    headers, interview = await start(client)
    await answer(client, headers, interview, 1)
    wrong_number = EvaluationSet(evaluations=[])
    use_provider(LLMOutputError("cut off"), lambda _: wrong_number)
    assert (await complete(client, headers, interview)).status_code == 503

    url = f"{API}/interviews/{interview['id']}"
    reopened = (await client.get(url, headers=headers)).json()
    assert reopened["status"] == "in_progress"
    assert reopened["questions"][0]["answer"]
    assert (await complete(client, headers, interview)).status_code == 200


async def test_double_click_scores_once(client, db_session, use_provider):
    provider = use_provider()
    headers, interview = await start(client)
    await answer(client, headers, interview, 1)
    provider.called.clear()
    provider.may_answer.clear()
    first = asyncio.create_task(complete(client, headers, interview))
    await asyncio.wait_for(provider.called.wait(), 10)
    # While the AI is busy: no second scoring, and no changing the answers
    assert (await complete(client, headers, interview)).status_code == 409
    assert (await answer(client, headers, interview, 1)).status_code == 409
    provider.may_answer.set()
    assert (await first).status_code == 200
    assert len(provider.prompts) == 2  # questions once, scoring once
    assert await db_session.scalar(select(func.count()).select_from(Feedback)) == 1


async def test_scoring_interrupted_by_a_crash(client, db_session):
    headers, interview = await start(client)
    await answer(client, headers, interview, 1)

    async def stuck_for(minutes):
        await db_session.execute(
            text(
                "UPDATE interviews SET status = 'evaluating', "
                f"updated_at = now() - interval '{minutes} minutes'"
            )
        )
        await db_session.commit()

    await stuck_for(5)
    assert (await answer(client, headers, interview, 2)).status_code == 409
    assert (await complete(client, headers, interview)).status_code == 409
    await stuck_for(11)
    assert (await complete(client, headers, interview)).status_code == 200


async def test_needs_an_answer(client):
    headers, interview = await start(client)
    assert (await complete(client, headers, interview)).status_code == 400
    await answer(client, headers, interview, 1)
    cleared = await answer(client, headers, interview, 1, words=0)
    assert cleared.json()["questions"][0]["answer"] is None
    assert (await complete(client, headers, interview)).status_code == 400
    assert (await answer(client, headers, interview, 1, words=5000)).status_code == 422


async def test_strangers_have_no_access(client):
    owner, interview = await start(client)
    eve, other = await start(client, "eve@example.com")
    assert (await answer(client, eve, interview, 1)).status_code == 404
    assert (await complete(client, eve, interview)).status_code == 404
    # Somebody else's question id inside your own interview
    mixed = {**other, "questions": interview["questions"]}
    assert (await answer(client, eve, mixed, 1)).status_code == 404
    url = f"{API}/interviews/{interview['id']}/questions/{uuid4()}/answer"
    assert (await client.put(url, headers=owner, json={"answer": "x"})).status_code == 404


async def test_tailored_questions_stay_out_of_the_bank(client, db_session):
    headers, _ = await start(client)
    assert (await client.get(f"{API}/questions", headers=headers)).json() == []
    question_id = await db_session.scalar(select(Question.id).limit(1))
    hidden = await client.get(f"{API}/questions/{question_id}", headers=headers)
    assert hidden.status_code == 404


async def test_delete_removes_everything(client, db_session):
    headers, interview = await start(client)
    await answer(client, headers, interview, 1)
    await complete(client, headers, interview)
    url = f"{API}/interviews/{interview['id']}"
    assert (await client.delete(url, headers=headers)).status_code == 204
    for model in (Interview, Question, Response, Feedback):
        assert await db_session.scalar(select(func.count()).select_from(model)) == 0


async def test_deleting_the_user_in_sql_cascades(client, db_session):
    await start(client)
    await db_session.execute(text("DELETE FROM users"))
    assert await db_session.scalar(select(func.count()).select_from(Question)) == 0
