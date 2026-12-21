"""End-to-end API tests: real app, real database, no mocks."""

from uuid import uuid4

import pytest
from httpx import AsyncClient
from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import create_password_reset_token
from app.main import app, handle_app_exception
from app.models.user import User

API = "/api/v1"
PASSWORD = "SecurePass123!"


async def register(client: AsyncClient, email: str = "ada@example.com", **extra) -> dict:
    body = {"email": email, "password": PASSWORD, "password_confirm": PASSWORD, **extra}
    response = await client.post(f"{API}/auth/register", json=body)
    assert response.status_code == 201, response.text
    return response.json()


def bearer(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def auth(account: dict) -> dict[str, str]:
    return bearer(account["tokens"]["access_token"])


async def make_admin(db: AsyncSession, account: dict) -> None:
    await db.execute(
        update(User).where(User.email == account["user"]["email"]).values(is_superuser=True)
    )
    await db.commit()


async def test_app_starts_and_stops(database):
    async with app.router.lifespan_context(app):
        pass


async def test_health(client):
    assert (await client.get("/health")).json() == {"status": "healthy"}


class TestAuth:
    async def test_register_login_and_profile(self, client):
        created = await register(client, full_name="Ada Lovelace")
        assert created["user"]["full_name"] == "Ada Lovelace"
        assert "hashed_password" not in created["user"]

        login = await client.post(
            f"{API}/auth/login", json={"email": "ADA@example.com", "password": PASSWORD}
        )
        assert login.status_code == 200
        me = await client.get(f"{API}/users/me", headers=auth(login.json()))
        assert me.status_code == 200
        assert me.json()["id"] == created["user"]["id"]

    async def test_register_without_name(self, client):
        assert (await register(client))["user"]["full_name"] == "ada"

    async def test_duplicate_email(self, client):
        await register(client)
        body = {"email": "Ada@example.com", "password": PASSWORD, "password_confirm": PASSWORD}
        assert (await client.post(f"{API}/auth/register", json=body)).status_code == 409

    async def test_underscore_in_email_is_not_a_wildcard(self, client):
        await register(client, "adaXl@example.com")
        await register(client, "ada_l@example.com")

    async def test_password_too_long_for_bcrypt(self, client):
        long = "Aa1!" + "é" * 40  # 44 characters, 84 bytes
        body = {"email": "a@example.com", "password": long, "password_confirm": long}
        assert (await client.post(f"{API}/auth/register", json=body)).status_code == 422
        login = await client.post(
            f"{API}/auth/login", json={"email": "a@example.com", "password": long}
        )
        assert login.status_code == 401

    @pytest.mark.parametrize("weak", ["weakpass1", "NoDigits!!", "NOLOWER1!", "Sh0rt!"])
    async def test_weak_passwords_are_refused(self, client, weak):
        body = {"email": "a@example.com", "password": weak, "password_confirm": weak}
        assert (await client.post(f"{API}/auth/register", json=body)).status_code == 422
        account = await register(client)
        token = create_password_reset_token(account["user"]["id"])
        assert (await self.confirm_reset(client, token, weak)).status_code == 422

    async def test_wrong_password_and_unknown_user_look_the_same(self, client):
        await register(client)
        answers = [
            await client.post(f"{API}/auth/login", json={"email": e, "password": "WrongPass1!"})
            for e in ("ada@example.com", "nobody@example.com")
        ]
        assert [a.status_code for a in answers] == [401, 401]
        assert answers[0].json() == answers[1].json()

    async def test_refresh(self, client):
        account = await register(client)
        response = await client.post(
            f"{API}/auth/refresh", json={"refresh_token": account["tokens"]["refresh_token"]}
        )
        assert response.status_code == 200
        me = await client.get(
            f"{API}/users/me", headers=bearer(response.json()["access_token"])
        )
        assert me.status_code == 200

    async def test_each_token_type_only_does_its_own_job(self, client):
        account = await register(client)
        reset = create_password_reset_token(account["user"]["id"])
        access = account["tokens"]["access_token"]
        refresh = account["tokens"]["refresh_token"]

        for token in (refresh, reset, "garbage"):
            assert (
                await client.get(f"{API}/users/me", headers=bearer(token))
            ).status_code == 401
        for token in (access, reset):
            response = await client.post(f"{API}/auth/refresh", json={"refresh_token": token})
            assert response.status_code == 401
        for token in (access, refresh):
            response = await self.confirm_reset(client, token)
            assert response.status_code == 401

    @staticmethod
    async def confirm_reset(client, token, password="BrandNew456!"):
        body = {"token": token, "new_password": password, "new_password_confirm": password}
        return await client.post(f"{API}/auth/password-reset/confirm", json=body)

    async def test_password_reset(self, client):
        account = await register(client)
        token = create_password_reset_token(account["user"]["id"])
        assert (await self.confirm_reset(client, token)).status_code == 200

        for password, expected in ((PASSWORD, 401), ("BrandNew456!", 200)):
            body = {"email": "ada@example.com", "password": password}
            response = await client.post(f"{API}/auth/login", json=body)
            assert response.status_code == expected

    async def test_reset_request_does_not_reveal_accounts(self, client):
        await register(client)
        answers = [
            await client.post(f"{API}/auth/password-reset", json={"email": e})
            for e in ("ada@example.com", "nobody@example.com")
        ]
        assert [a.status_code for a in answers] == [200, 200]
        assert answers[0].json() == answers[1].json()


class TestUsers:
    async def test_update_profile(self, client):
        account = await register(client)
        response = await client.patch(
            f"{API}/users/me",
            headers=auth(account),
            json={"full_name": "New Name", "email": None},
        )
        assert response.status_code == 200
        assert response.json()["full_name"] == "New Name"
        assert response.json()["email"] == "ada@example.com"

    async def test_cannot_take_another_users_email(self, client):
        await register(client, "taken@example.com")
        account = await register(client)
        response = await client.patch(
            f"{API}/users/me", headers=auth(account), json={"email": "TAKEN@example.com"}
        )
        assert response.status_code == 409

    async def test_deleted_account_is_locked_out(self, client):
        account = await register(client)
        deleted = await client.delete(f"{API}/users/me", headers=auth(account))
        assert deleted.status_code == 204
        assert (await client.get(f"{API}/users/me", headers=auth(account))).status_code == 403

    async def test_admin_routes(self, client, db_session):
        admin = await register(client, "admin@example.com")
        user = await register(client)
        user_url = f"{API}/users/{user['user']['id']}"
        for path in ("", "/stats/overview", f"/{user['user']['id']}"):
            response = await client.get(f"{API}/users{path}", headers=auth(admin))
            assert response.status_code == 403

        await make_admin(db_session, admin)
        assert (await client.delete(user_url, headers=auth(admin))).status_code == 204
        everyone = await client.get(f"{API}/users", headers=auth(admin))
        assert len(everyone.json()) == 2
        active = await client.get(f"{API}/users?active_only=true", headers=auth(admin))
        assert len(active.json()) == 1
        restored = await client.post(f"{user_url}/restore", headers=auth(admin))
        assert restored.json()["is_active"] is True
        missing = await client.post(f"{API}/users/{uuid4()}/restore", headers=auth(admin))
        assert missing.status_code == 404


class TestInterviews:
    async def test_crud(self, client):
        headers = auth(await register(client))
        created = await client.post(
            f"{API}/interviews", headers=headers, json={"title": "Backend", "target_role": "Dev"}
        )
        assert created.status_code == 201, created.text
        assert created.json()["interview_type"] == "mixed"
        url = f"{API}/interviews/{created.json()['id']}"

        updated = await client.patch(
            url, headers=headers, json={"notes": "Practise", "title": None}
        )
        assert updated.json()["notes"] == "Practise"
        assert updated.json()["title"] == "Backend"
        assert len((await client.get(f"{API}/interviews", headers=headers)).json()) == 1
        assert (await client.delete(url, headers=headers)).status_code == 204
        assert (await client.get(url, headers=headers)).status_code == 404

    async def test_users_cannot_set_their_own_score(self, client):
        headers = auth(await register(client))
        created = await client.post(f"{API}/interviews", headers=headers, json={"target_role": "X"})
        response = await client.patch(
            f"{API}/interviews/{created.json()['id']}",
            headers=headers,
            json={"overall_score": 100, "status": "completed"},
        )
        assert response.json()["overall_score"] is None
        assert response.json()["status"] == "scheduled"

    async def test_other_users_interview_is_hidden(self, client):
        owner = auth(await register(client))
        stranger = auth(await register(client, "eve@example.com"))
        created = await client.post(f"{API}/interviews", headers=owner, json={"target_role": "X"})
        url = f"{API}/interviews/{created.json()['id']}"
        assert (await client.get(url, headers=stranger)).status_code == 404
        patched = await client.patch(url, headers=stranger, json={"notes": "x"})
        assert patched.status_code == 404
        assert (await client.delete(url, headers=stranger)).status_code == 404
        assert (await client.get(url, headers=owner)).status_code == 200

    @pytest.mark.parametrize("bad", [{"difficulty_level": 11}, {"interview_type": "nope"}, {"target_role": " "}])
    async def test_invalid_input(self, client, bad):
        headers = auth(await register(client))
        response = await client.post(
            f"{API}/interviews", headers=headers, json={"target_role": "X", **bad}
        )
        assert response.status_code == 422


class TestQuestions:
    async def test_only_admins_create(self, client, db_session):
        account = await register(client)
        headers = auth(account)
        body = {"text": "Why?", "category": "behavioral", "difficulty": "easy"}
        denied = await client.post(f"{API}/questions", headers=headers, json=body)
        assert denied.status_code == 403

        await make_admin(db_session, account)
        created = await client.post(f"{API}/questions", headers=headers, json=body)
        assert created.status_code == 201
        found = await client.get(f"{API}/questions/{created.json()['id']}", headers=headers)
        assert found.json()["text"] == "Why?"
        easy = await client.get(f"{API}/questions?difficulty=easy", headers=headers)
        hard = await client.get(f"{API}/questions?difficulty=hard", headers=headers)
        assert (len(easy.json()), len(hard.json())) == (1, 0)
        missing = await client.get(f"{API}/questions/{uuid4()}", headers=headers)
        assert missing.status_code == 404


async def test_seed_database(clean_db, db_session):
    from sqlalchemy import func, select

    from app.db.init_db import seed_database
    from app.models.question import Question

    await seed_database()
    assert await db_session.scalar(select(func.count()).select_from(Question)) == 5


async def test_server_errors_do_not_leak_details():
    from starlette.requests import Request

    from app.core.exceptions import DatabaseError

    request = Request({"type": "http", "method": "GET", "path": "/", "headers": []})
    response = await handle_app_exception(request, DatabaseError("SELECT secret"))
    assert response.status_code == 500
    assert b"secret" not in response.body
