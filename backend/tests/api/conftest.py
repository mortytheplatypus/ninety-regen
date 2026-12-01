import asyncio

import asyncpg
import pytest
from fastapi.testclient import TestClient
from httpx import ASGITransport, AsyncClient

from app.core.db import get_conn
from app.main import app
from tests.conftest import _run_on, reset_test_db


@pytest.fixture
async def api(conn):
    """HTTP client whose requests all run on the test's rolled-back connection."""
    async def same_conn():
        yield conn

    app.dependency_overrides[get_conn] = same_conn
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        yield client
    app.dependency_overrides.clear()


@pytest.fixture
async def live_api(test_db):
    """HTTP client on a real pool over the seeded test DB. Writes really commit (concurrency tests),
    so the DB is reset to the seed afterwards for the next test."""
    pool = await asyncpg.create_pool(test_db)
    # ASGITransport skips the lifespan, so hand the app this pool directly.
    app.state.pool = pool
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        yield client
    del app.state.pool
    async with pool.acquire() as c:
        await reset_test_db(c)
    await pool.close()


@pytest.fixture
def live_client(test_db, monkeypatch):
    """Sync TestClient running the real app (lifespan and pool) on the test DB; supports websockets.
    Writes commit, so the DB is reset to the seed afterwards."""
    monkeypatch.setattr("app.core.db.PG_DSN", test_db)  # the lifespan's pool opens on the test DB
    with TestClient(app) as client:
        yield client
    asyncio.run(_run_on(test_db, reset_test_db))
