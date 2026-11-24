import json
from datetime import date, datetime
from pathlib import Path

import pytest

SEED_FILE = Path(__file__).resolve().parents[3] / "db" / "seed.json"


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
