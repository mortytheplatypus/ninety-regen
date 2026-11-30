"""Needs the db container up, migrated and seeded. Each test rolls back."""
import json
from datetime import date, datetime, timezone

import asyncpg
import pytest

from seed.load import SEED_FILE, load


async def fails(conn, sql, *args):
    """The database itself must reject the statement; the savepoint keeps the outer tx usable."""
    with pytest.raises(asyncpg.IntegrityConstraintViolationError):
        async with conn.transaction():
            await conn.execute(sql, *args)


ISSUE = (
    "INSERT INTO issues (id,team_id,title,owner_id,priority,created_at,solved_at,resolution_note,"
    "source_measurable_id,source_week_start) VALUES ('x1','team_lead','t','u1',$1,now(),$2,$3,$4,$5)"
)
NOW = datetime.now(timezone.utc)


async def test_bad_priority(conn):
    await fails(conn, ISSUE, 6, None, None, None, None)
    await fails(conn, ISSUE, 0, None, None, None, None)


async def test_solved_without_note(conn):
    await fails(conn, ISSUE, 1, NOW, None, None, None)
    await fails(conn, ISSUE, 1, NOW, "  ", None, None)


async def test_half_set_source(conn):
    await fails(conn, ISSUE, 1, None, None, "m1", None)
    await fails(conn, ISSUE, 1, None, None, None, date(2026, 11, 2))


async def test_non_monday_week(conn):
    await fails(conn, ISSUE, 1, None, None, "m2", date(2026, 11, 3))
    await fails(conn, "INSERT INTO measurable_scores VALUES ('m1','2026-11-03',1)")


async def test_duplicate_open_issue_source(conn):
    # i5 is already open for m1 / 2026-11-02
    await fails(conn, ISSUE, 1, None, None, "m1", date(2026, 11, 2))


async def test_rating_range(conn):
    await fails(conn, "INSERT INTO meeting_ratings VALUES ('mt1','u5',0)")
    await fails(conn, "INSERT INTO meeting_ratings VALUES ('mt1','u5',11)")


async def test_second_open_meeting(conn):
    sql = "INSERT INTO meetings VALUES ($1,'team_lead','u1','scorecard',now(),now(),NULL,NULL)"
    await conn.execute(sql, "x1")
    await fails(conn, sql, "x2")


async def test_todo_issue_must_be_same_team(conn):
    # i1 belongs to team_lead
    await fails(conn, "INSERT INTO todos VALUES ('x1','team_sales','t','u1','2026-11-20',NULL,'i1',now())")


async def test_seed_rerun_changes_nothing(conn):
    tables = ["users", "measurable_scores", "issues", "todos", "meetings", "meeting_ratings"]
    before = [await conn.fetchval(f"SELECT count(*) FROM {t}") for t in tables]
    await load(conn, json.loads(SEED_FILE.read_text(encoding="utf-8")))
    after = [await conn.fetchval(f"SELECT count(*) FROM {t}") for t in tables]
    assert before == after == [9, 83, 9, 20, 2, 7]


async def test_issue_source_must_be_same_team(conn):
    # m1 belongs to team_lead (002 migration)
    await fails(conn, "INSERT INTO issues (id,team_id,title,owner_id,created_at,source_measurable_id,source_week_start) "
                      "VALUES ('x1','team_sales','t','u1',now(),'m1','2026-10-26')")
