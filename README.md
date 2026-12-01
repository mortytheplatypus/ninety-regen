# Ninety Regen

## Contents

- [How to run](#how-to-run)
  - [Using Docker](#usind-docker)
  - [Without Docker](#without-docker)
- [How to access](#how-to-access)
- [Tests](#tests)
- [Rules report](#rules-report)
- [Decision record](#decision-record)
- [Assumptions](#assumptions)
- [Known limitations](#known-limitations)
- [AI tools used](#ai-tools-used)

## How to run

### Usind Docker

```bash
cp .env.example .env            # set the variables (ports, DB credentials, JWT secret)

docker compose up -d --build    # db + backend + frontend
```

`docker compose up` also prepares the database with seed data. 

This is done by the backend `Dockerfile`: (`alembic upgrade head && python -m seed.load`) before starting uvicorn, so no manual seed step is needed. 

Re-seeding is safe (`ON CONFLICT DO NOTHING`); `docker compose down -v` wipes the data to start fresh.

**Default ports (set in `.env`)**

- Backend: `BACKEND_PORT=8000` 
- Frontend: `FRONTEND_PORT=3000` 
- Database: `DB_PORT=5432`

For cross-origin deployment, update `CORS_ORIGINS` and `NEXT_PUBLIC_API_URL` to match.

### Without Docker 

Start Postgres, and update environment variables for *backend* and *frontend* and then:


```bash
# Backend
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
alembic upgrade head && python -m seed.load
uvicorn app.main:app

# Frontend
cd frontend && npm i && npm run dev
```

## How to access

- App: <http://localhost:3000>. Use `localhost`, not `127.0.0.1`: the session cookie and CORS are tied to it.
- API docs (Swagger UI): <http://localhost:8000/docs>.
- Sign in with password `ninety` as any seeded user, e.g. `avery@acme.test` (Admin), `blake@acme.test` (Team Member), `ellis@acme.test` (Observer). Use a private window to be a second user.

## Tests

Needs the Postgres from the setup above running.

```bash
cd backend && python -m pytest
```

## Rules report

```bash
docker compose run --rm -e APP_CLOCK=frozen backend python -m app.report > rules_report.json
```

Prints every 2.6 rule value for a freshly seeded database as JSON, computed at `APP_NOW`. The committed `rules_report.json` is its output. Set `APP_NOW` to run it at another date.

## Decision record

See [docs/decisions.md](docs/decisions.md).

## Assumptions

- "Today" and week boundaries use `America/Chicago`; time comes from one clock set by `APP_NOW`, not the system clock.
- Weeks start on Monday.
- One backend worker (the WebSocket hub is in-process).
- Run locally on plain HTTP at `localhost`.
- One active meeting per team at a time.
- Issues from a Rock or To-Do may repeat; only one open Issue per Measurable and week is enforced (see the decision record).

## Known limitations

- The WebSocket hub is in-process, so one backend worker only (upgrade path: Postgres LISTEN/NOTIFY).
- In `live` mode the clock restarts from `APP_NOW` whenever the backend restarts, so a meeting running across a restart shows a stuck timer. Start a new meeting.
- No rate limiting or lockout on sign-in; the cookie is not `Secure` (plain-HTTP localhost).

## AI tools used

Only Claude (Claude Code, Anthropic) was used, as both an assistant and guide. I led the work and made the decisions: the API pattern, the layered file structure (routers, services, repositories), the data model, and what to build and in what order. Claude proposed options, explained trade-offs, and wrote code and tests to those decisions across the backend, frontend, rules report, and docs. I reviewed every change and made all commits myself.
