import asyncio
import json
import os
import subprocess
import sys
from datetime import date, datetime
from pathlib import Path

import asyncpg
import pytest

# Tests always run at the seed's fixed "now", whatever the environment says (compose runs the app live).
# Set before any app import: app.core.config reads these once.
os.environ.update(APP_CLOCK="frozen", APP_NOW="2026-11-11T15:00:00Z")
os.environ.setdefault("JWT_SECRET", "test-only-secret")

from app.core.config import DB_NAME
from app.core.db import PG_DSN
from seed.load import SEED_FILE, load

# Tests never touch the dev DB: they run on its `_test` twin, so browser edits can't break them.
TEST_DB = f"{DB_NAME}_test"
TEST_DSN = PG_DSN.rsplit("/", 1)[0] + "/" + TEST_DB


def parse_timestamp(text):
    if not text:
        return None
    return datetime.fromisoformat(text.replace("Z", "+00:00"))


@pytest.fixture(scope="session")
def seed():
    """seed.json with timestamps and dates parsed, the shape the rules expect."""
    data = json.loads(SEED_FILE.read_text(encoding="utf-8"))

    for issue in data["issues"]:
        issue["created_at"] = parse_timestamp(issue["created_at"])
        issue["solved_at"] = parse_timestamp(issue["solved_at"])
        if issue["source"]:
            issue["source"]["week_start"] = date.fromisoformat(issue["source"]["week_start"])

    for todo in data["todos"]:
        todo["created_at"] = parse_timestamp(todo["created_at"])
        todo["done_at"] = parse_timestamp(todo["done_at"])
        todo["due_date"] = date.fromisoformat(todo["due_date"])

    for milestone in data["milestones"]:
        milestone["due_date"] = date.fromisoformat(milestone["due_date"])

    for meeting in data["meetings"]:
        meeting["started_at"] = parse_timestamp(meeting["started_at"])
        meeting["ended_at"] = parse_timestamp(meeting["ended_at"])

    data["score_map"] = {}
    for score in data["scores"]:
        week_start = date.fromisoformat(score["week_start"])
        data["score_map"][(score["measurable_id"], week_start)] = score["value"]

    return data


async def reset_test_db(conn):
    """Empty every app table and reseed, so the test DB holds exactly seed.json."""
    tables = await conn.fetch("SELECT tablename FROM pg_tables WHERE schemaname = 'public' AND tablename <> 'alembic_version'")
    async with conn.transaction():
        await conn.execute(f"TRUNCATE {', '.join(t['tablename'] for t in tables)} CASCADE")
        await load(conn, json.loads(SEED_FILE.read_text(encoding="utf-8")))


async def _run_on(dsn, fn):
    """Run fn(conn) on a fresh connection to dsn."""
    c = await asyncpg.connect(dsn)
    try:
        await fn(c)
    finally:
        await c.close()


async def _create_test_db(c):
    if not await c.fetchval("SELECT 1 FROM pg_database WHERE datname = $1", TEST_DB):
        await c.execute(f'CREATE DATABASE "{TEST_DB}"')


@pytest.fixture(scope="session")
def test_db():
    """Once per run: create `<DB_NAME>_test` if missing, migrate it, reset it to the seed. Returns its DSN."""
    asyncio.run(_run_on(PG_DSN, _create_test_db))
    # Alembic's env.py builds its URL from DB_NAME, so point it at the test DB.
    subprocess.run([sys.executable, "-m", "alembic", "upgrade", "head"], check=True,
                   cwd=Path(__file__).resolve().parents[1], env={**os.environ, "DB_NAME": TEST_DB})
    asyncio.run(_run_on(TEST_DSN, reset_test_db))
    return TEST_DSN


@pytest.fixture
async def conn(test_db):
    """A connection to the seeded test DB. Everything the test does is rolled back."""
    c = await asyncpg.connect(test_db)
    tx = c.transaction()
    await tx.start()
    yield c
    await tx.rollback()
    await c.close()
