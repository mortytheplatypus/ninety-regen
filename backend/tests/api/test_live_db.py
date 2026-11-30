import asyncpg

from tests.api.test_reads import as_user
from tests.conftest import TEST_DB, reset_test_db


async def test_live_api_uses_real_pool_on_test_db(live_api, test_db):
    res = await live_api.get("/api/teams/team_lead/issues", headers=as_user("u3"))
    assert res.status_code == 200 and res.json()

    c = await asyncpg.connect(test_db)
    try:
        assert await c.fetchval("SELECT current_database()") == TEST_DB
    finally:
        await c.close()


async def test_reset_undoes_committed_writes(live_api, test_db, seed):
    c = await asyncpg.connect(test_db)
    try:
        await c.execute("DELETE FROM todos")
        assert await c.fetchval("SELECT count(*) FROM todos") == 0
        await reset_test_db(c)
        assert await c.fetchval("SELECT count(*) FROM todos") == len(seed["todos"])
    finally:
        await c.close()
