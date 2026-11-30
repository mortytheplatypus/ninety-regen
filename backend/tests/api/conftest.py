import asyncio
import json
import os
import subprocess
import sys
from pathlib import Path

import asyncpg
import pytest
from httpx import ASGITransport, AsyncClient

from app.core.config import DB_NAME
from app.db import PG_DSN, get_conn
from app.main import app
from seed.load import SEED_FILE, load

TEST_DB = f"{DB_NAME}_test"
TEST_DSN = PG_DSN.rsplit("/", 1)[0] + "/" + TEST_DB


@pytest.fixture
async def api(conn):
    """HTTP client whose requests all run on the test's rolled-back connection."""
    async def same_conn():
        yield conn

    app.dependency_overrides[get_conn] = same_conn
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        yield client
    app.dependency_overrides.clear()


@pytest.fixture(scope="session")
def test_db():
    """Creates `<DB_NAME>_test` if missing and migrates it, once per run. The dev DB is never touched."""
    async def create():
        c = await asyncpg.connect(PG_DSN)
        try:
            if not await c.fetchval("SELECT 1 FROM pg_database WHERE datname = $1", TEST_DB):
                await c.execute(f'CREATE DATABASE "{TEST_DB}"')
        finally:
            await c.close()

    asyncio.run(create())
    # Alembic's env.py builds its URL from DB_NAME, so point it at the test DB.
    subprocess.run([sys.executable, "-m", "alembic", "upgrade", "head"], check=True,
                   cwd=Path(__file__).resolve().parents[2], env={**os.environ, "DB_NAME": TEST_DB})
    return TEST_DSN


async def reset_test_db(conn):
    """Empty every app table and reseed, so each test starts from seed.json."""
    tables = await conn.fetch("SELECT tablename FROM pg_tables WHERE schemaname = 'public' AND tablename <> 'alembic_version'")
    async with conn.transaction():
        await conn.execute(f"TRUNCATE {', '.join(t['tablename'] for t in tables)} CASCADE")
        await load(conn, json.loads(SEED_FILE.read_text(encoding="utf-8")))


@pytest.fixture
async def live_api(test_db):
    """HTTP client on a real pool over the freshly reset test DB. Writes really commit (concurrency tests)."""
    pool = await asyncpg.create_pool(test_db)
    async with pool.acquire() as c:
        await reset_test_db(c)
    # ASGITransport skips the lifespan, so hand the app this pool directly.
    app.state.pool = pool
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        yield client
    del app.state.pool
    await pool.close()
