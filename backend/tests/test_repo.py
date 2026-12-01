"""load_team returns, for every team, exactly the seed rows the rules tests use."""
from decimal import Decimal

import pytest

from app.repositories.teams import load_team


def norm(x):
    """Postgres numeric comes back as Decimal, seed.json has int/float: compare both as Decimal."""
    if isinstance(x, dict):
        return {k: norm(v) for k, v in x.items()}
    if isinstance(x, list):
        return [norm(v) for v in x]
    if isinstance(x, (int, float, Decimal)) and not isinstance(x, bool):
        return Decimal(str(x))
    return x


def by_id(rows):
    return {r["id"]: norm(r) for r in rows}


@pytest.mark.parametrize("team_id", ["team_lead", "team_sales", "team_ops"])
async def test_load_team_matches_seed(conn, seed, team_id):
    got = await load_team(conn, team_id)

    def team(key):
        return [r for r in seed[key] if r["team_id"] == team_id]

    measurable_ids = {m["id"] for m in team("measurables")}
    rock_ids = {r["id"] for r in team("rocks")}

    assert by_id(got["measurables"]) == by_id(team("measurables"))
    assert norm(got["score_map"]) == norm({k: v for k, v in seed["score_map"].items() if k[0] in measurable_ids})
    assert by_id(got["rocks"]) == by_id(team("rocks"))
    assert by_id(got["milestones"]) == by_id([m for m in seed["milestones"] if m["rock_id"] in rock_ids])
    # the seed has no Rock- or To-Do-sourced Issues; load_team always carries those two keys
    assert by_id(got["issues"]) == by_id([{**i, "source_rock": None, "source_todo": None} for i in team("issues")])
    assert by_id(got["todos"]) == by_id(team("todos"))
    assert by_id(got["meetings"]) == by_id(team("meetings"))
    assert got["measurables"], "every team has measurables"


async def test_load_team_skips_active_meetings(conn):
    await conn.execute("INSERT INTO meetings VALUES ('x1','team_lead','u1','scorecard',now(),now(),NULL,NULL)")
    assert "x1" not in {m["id"] for m in (await load_team(conn, "team_lead"))["meetings"]}
