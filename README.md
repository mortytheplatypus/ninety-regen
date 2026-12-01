# Ninety Regen

Weekly team operating system: **Measure** (Scorecard), **Commit** (Rocks, To-Dos), **Resolve** (Issues), and a live **Level 10 Meeting** that runs all three. Next.js + shadcn/ui frontend, FastAPI backend, Postgres.

## Run

```bash
cp .env.example .env            # then edit it: JWT_SECRET=<anything long>, DB_HOST=db, APP_CLOCK=live
docker compose up --build       # db + backend (migrates, seeds) + frontend
```

App: <http://localhost:3000> (use `localhost`, not `127.0.0.1`: the session cookie and CORS are tied to it). API docs: <http://localhost:8000/docs>.
Sign in as any seeded user with password `ninety`, e.g. `avery@acme.test` (Admin), `blake@acme.test` (Team Member), `ellis@acme.test` (Observer). Use a private window for a second user.

Without Docker (keep `DB_HOST=localhost` in `backend/.env`, and `APP_CLOCK=live` for working meeting timers): start Postgres, then `cd backend && pip install -r requirements.txt && alembic upgrade head && python -m seed.load && uvicorn app.main:app`, and `cd frontend && npm i && npm run dev`.
Re-seeding is safe (`ON CONFLICT DO NOTHING`). To reset to `db/seed.json` exactly, drop the schema and migrate again (`docker compose down -v` does it).

## Tests

```bash
cd backend && pytest                                    # 167 tests, unattended
docker compose run --rm backend pytest                  # same, in the container
```

Covers every 2.6 rule with boundaries (`tests/rules`), DB constraints, authorization (cross-team read refused, Observer writes refused), concurrent Make it an Issue (10 parallel requests, one Issue), meetings, WebSocket sync, auth and CORS. Frontend checks: `npm run lint` and `npx tsc --noEmit`.

**Fixtures and clock.** Tests force `APP_CLOCK=frozen`, `APP_NOW=2026-11-11T15:00:00Z` (the seed's "now"), whatever the environment says. They never touch the dev database: a `<DB_NAME>_test` twin is created, migrated and reset to the seed once per run; each test rolls back, and the concurrency/WebSocket tests use a real pool and reset after themselves. The running app uses `APP_CLOCK=live` (starts at `APP_NOW`, then ticks), because a frozen clock would freeze meeting timers.

## Rules report

```bash
docker compose run --rm -e APP_CLOCK=frozen backend python -m app.report > rules_report.json
```

Prints every 2.6 value for a freshly seeded database as JSON, computed from the data at `APP_NOW`; the committed `rules_report.json` is its output. Set `APP_NOW` to run it at another date.

## Layout

- `backend/app/routers/`: thin HTTP endpoints (teams reads, scorecard, issues, todos, meetings, auth, ws). They parse the request and call a service.
- `backend/app/services/`: business logic per area; applies the rules, calls repositories, publishes live updates. Raises `ServiceError` (`app/errors.py`), never `HTTPException`.
- `backend/app/repositories/`: all database access; the SQL strings live in `app/queries.py` as `QUERY.<AREA>.<NAME>`. `repositories/teams.py` turns DB rows into the shapes the rules consume (`report.py` and the API both use it).
- `backend/app/rules/`: pure business rules (time, status, completion, Rocks, Issue order, rating). "Now" is always passed in.
- `backend/app/core/`: config, clock, DB pool, WebSocket hub. `app/deps.py` holds the access policy; `app/schemas.py` the request/response models.
- `frontend/src/components/team|meeting/`: the Team and Meeting pages. Decisions: [docs/decisions.md](docs/decisions.md).

## Assumptions

- Forbidden team: `403`; unknown team or record: `404`. State conflicts (already solved, off-track required, meeting ended): `409`.
- "Issues solved / To-Dos created during the meeting" means timestamped inside `[started_at, ended_at]`.
- A To-Do owner must be an Admin or Team Member of the Issue's team.
- Observers can read and join meetings; Admins act in every team.
- Solving an Issue in the UI creates its To-Do first, then marks the Issue solved (the To-Do text becomes the resolution note).

## Beyond the spec

- Make it an Issue from an off-track **Rock** or an unfinished **To-Do**, with an editable title. Unlike the Scorecard, these allow many Issues per source (see decisions).
- Facilitator-only timer speed (1x/10x/60x/120x) for demos, stored on the meeting so every screen agrees.

## Known limitations

- **No Playwright end-to-end test yet.** Real-time sync is covered at the API/WebSocket level only.
- The WebSocket hub is in-process: one backend worker only (upgrade path: Postgres LISTEN/NOTIFY).
- In `live` mode the clock restarts from `APP_NOW` whenever the backend restarts, so a meeting running across a restart shows a stuck timer. Start a new meeting.
- No rate limiting or lockout on sign-in; cookie is not `Secure` (plain-HTTP localhost).
- Scores and Issue priority are last-write-wins (no lost-update protection); no audit trail.
- Rocks and Milestones are read-only, as specified.

## AI tools

Claude Code (Claude) wrote most of the code and tests in small reviewed steps: schema and migrations, rules, repo and report, API, WebSocket, the frontend pages and this documentation. I reviewed and ran everything, chose the design, and can explain any part.
