# Deployment

Everything runs on one server with `docker-compose.prod.yml`:

- **web**: Caddy. Serves the built app, passes `/api` on, and gets the HTTPS certificate by itself.
- **backend**: FastAPI. Updates the database tables each time it starts.
- **db**: PostgreSQL. Not reachable from outside.

## You need

- A Linux server with Docker and about 2 GB of memory
- A domain whose DNS points to the server, with ports 80 and 443 open
- An Anthropic or OpenAI API key

Set a monthly spending limit in your AI provider's console too. The app's own limits count
requests, not money.

## First time

```bash
git clone https://github.com/Bajidaan/interview-prep-platform.git
cd interview-prep-platform
cp .env.production.example .env
nano .env    # fill in the domain, both secrets and the AI key
docker compose -f docker-compose.prod.yml up -d --build --wait
```

Open your domain, create an account and run one interview.

If something is missing, the backend does not start. The reason is in its log:

```bash
docker compose -f docker-compose.prod.yml logs backend
```

## Update

Make a backup first, then:

```bash
git pull
docker compose -f docker-compose.prod.yml up -d --build --wait
```

## Back up and restore

```bash
docker compose -f docker-compose.prod.yml exec -T db \
  pg_dump -U interview_user -Fc interview_prep > backup.dump
```

Keep copies on another machine. This restore replaces the current data:

```bash
docker compose -f docker-compose.prod.yml stop backend
docker compose -f docker-compose.prod.yml exec -T db \
  pg_restore -U interview_user -d interview_prep --clean --if-exists < backup.dump
docker compose -f docker-compose.prod.yml start backend
```

## Limits

| What | Default | Setting |
|---|---|---|
| Interviews per user in 24 hours | 5 | `INTERVIEWS_PER_USER_PER_DAY` |
| Requests to write questions, all users, in 24 hours | 100 | `AI_JOBS_PER_DAY` |
| Requests to score, all users, in 24 hours | 100 | `AI_JOBS_PER_DAY` |
| Logins per IP address and minute | 10 | in `backend/app/api/v1/auth.py` |
| Sign-ups per IP address and hour | 10 | in `backend/app/api/v1/auth.py` |

After changing `.env`, run the `up` command again.

Login and sign-up counts are kept in memory, so the backend must stay a single process. If
something else sits in front of Caddy, such as Cloudflare, all visitors share its address until
`trusted_proxies` is set in `frontend/Caddyfile`.

## Not built yet

- Emails, so nobody can reset a forgotten password by themselves
- Monitoring. `GET /health` answers while the backend is running
