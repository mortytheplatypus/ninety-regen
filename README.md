# Ninety Regen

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

## Rules report

```bash
docker compose run --rm -e APP_CLOCK=frozen backend python -m app.report > rules_report.json
```

Prints every 2.6 rule value for a freshly seeded database as JSON, computed at `APP_NOW`. The committed `rules_report.json` is its output. Set `APP_NOW` to run it at another date.

## Known limitations

- The WebSocket hub is in-process, so one backend worker only (upgrade path: Postgres LISTEN/NOTIFY).
- In `live` mode the clock restarts from `APP_NOW` whenever the backend restarts, so a meeting running across a restart shows a stuck timer. Start a new meeting.
- No rate limiting or lockout on sign-in; the cookie is not `Secure` (plain-HTTP localhost).
