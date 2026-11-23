"""Seed the DB from seed.json. Safe to rerun: ON CONFLICT DO NOTHING keyed on seed IDs."""
import asyncio
import json
import os
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

import asyncpg

from app.core.config import DATABASE_URL

SEED_FILE = Path(os.getenv("SEED_FILE", Path(__file__).resolve().parents[2] / "db" / "seed.json"))


def ts(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00")) if s else None


def d(s):
    return date.fromisoformat(s)


def num(v):
    return None if v is None else Decimal(str(v))


async def load(conn, s):
    co = s["company"]["id"]

    async def ins(sql, rows):
        await conn.executemany(sql + " ON CONFLICT DO NOTHING", rows)

    await ins("INSERT INTO companies VALUES ($1,$2,$3)",
              [(co, s["company"]["name"], s["company"]["timezone"])])
    await ins("INSERT INTO users VALUES ($1,$2,$3,$4,$5)",
              [(u["id"], co, u["name"], u["email"], u["role"]) for u in s["users"]])
    await ins("INSERT INTO teams VALUES ($1,$2,$3)", [(t["id"], co, t["name"]) for t in s["teams"]])
    await ins("INSERT INTO team_memberships VALUES ($1,$2)",
              [(m["team_id"], m["user_id"]) for m in s["memberships"]])
    await ins("INSERT INTO measurables VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9)",
              [(m["id"], m["team_id"], m["name"], m["owner_id"], m["unit"], m["goal"]["type"],
                num(m["goal"].get("value")), num(m["goal"].get("min")), num(m["goal"].get("max")))
               for m in s["measurables"]])
    await ins("INSERT INTO measurable_scores VALUES ($1,$2,$3)",
              [(x["measurable_id"], d(x["week_start"]), num(x["value"])) for x in s["scores"]])
    await ins("INSERT INTO rocks VALUES ($1,$2,$3,$4,$5,$6)",
              [(r["id"], r["team_id"], r["title"], r["owner_id"], r["quarter"], r["status"]) for r in s["rocks"]])
    await ins("INSERT INTO milestones VALUES ($1,$2,$3,$4,$5)",
              [(m["id"], m["rock_id"], m["title"], d(m["due_date"]), m["done"]) for m in s["milestones"]])
    await ins("INSERT INTO issues VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10)",
              [(i["id"], i["team_id"], i["title"], i["owner_id"], i["priority"], ts(i["created_at"]),
                ts(i["solved_at"]), i["resolution_note"],
                i["source"] and i["source"]["measurable_id"],
                i["source"] and d(i["source"]["week_start"])) for i in s["issues"]])
    await ins("INSERT INTO todos VALUES ($1,$2,$3,$4,$5,$6,$7,$8)",
              [(t["id"], t["team_id"], t["title"], t["owner_id"], d(t["due_date"]), ts(t["done_at"]),
                t["source_issue_id"], ts(t["created_at"])) for t in s["todos"]])
    # seeded meetings are over: park them on the last section
    await ins("INSERT INTO meetings VALUES ($1,$2,$3,'conclude',$4,$4,$5,NULL)",
              [(m["id"], m["team_id"], m["facilitator_id"], ts(m["started_at"]), ts(m["ended_at"]))
               for m in s["meetings"]])
    await ins("INSERT INTO meeting_attendees VALUES ($1,$2)",
              [(m["id"], u) for m in s["meetings"] for u in m["attendee_ids"]])
    await ins("INSERT INTO meeting_ratings VALUES ($1,$2,$3)",
              [(m["id"], r["user_id"], r["rating"]) for m in s["meetings"] for r in m["ratings"]])


async def main():
    seed = json.loads(SEED_FILE.read_text(encoding="utf-8"))
    conn = await asyncpg.connect(DATABASE_URL.replace("+asyncpg", ""))
    try:
        async with conn.transaction():
            await load(conn, seed)
    finally:
        await conn.close()
    print("seeded")


if __name__ == "__main__":
    asyncio.run(main())
