"""Request and response shapes for the REST API. Dates are company-time calendar dates; datetimes are UTC."""
from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel

from app.rules.constants import (
    ADMIN, AT_LEAST, AT_MOST, BETWEEN, COMPLETE, EXACTLY, OBSERVER, OFF_TRACK, ON_TRACK, PENDING, TEAM_MEMBER,
)

MeasurableStatus = Literal[ON_TRACK, OFF_TRACK, PENDING]
RockStatus = Literal[ON_TRACK, OFF_TRACK, COMPLETE]
Role = Literal[ADMIN, TEAM_MEMBER, OBSERVER]
GoalType = Literal[AT_LEAST, AT_MOST, BETWEEN, EXACTLY]


class TeamRef(BaseModel):
    id: str
    name: str


class Me(BaseModel):
    id: str
    name: str
    role: Role
    teams: list[TeamRef]  # every team in the company for admins


class Member(BaseModel):
    id: str
    name: str
    role: Role


class Goal(BaseModel):
    type: GoalType
    value: float | None = None
    min: float | None = None
    max: float | None = None


class ScoreCell(BaseModel):
    week: date
    value: float | None
    status: MeasurableStatus
    open_issue_id: str | None  # the unsolved Issue made from this cell, if any


class MeasurableRow(BaseModel):
    id: str
    name: str
    owner_id: str
    owner_name: str
    unit: str
    goal: Goal
    cells: list[ScoreCell]  # oldest week first


class Scorecard(BaseModel):
    weeks: list[date]  # 13 weeks ending with the current one
    current_week: date
    last_closed_week: date
    measurables: list[MeasurableRow]


class IssueSource(BaseModel):
    measurable_id: str
    measurable_name: str
    week_start: date


class Issue(BaseModel):
    id: str
    title: str
    owner_id: str
    owner_name: str
    priority: int | None
    created_at: datetime
    solved_at: datetime | None
    resolution_note: str | None
    source: IssueSource | None


class Todo(BaseModel):
    id: str
    title: str
    owner_id: str
    owner_name: str
    due_date: date
    done_at: datetime | None
    overdue: bool
    source_issue_id: str | None
    source_issue_title: str | None


class Completion(BaseModel):
    due: int
    done: int
    rate_percent: int
    meets_target: bool


class TodoList(BaseModel):
    todos: list[Todo]  # open first by due date, then done
    completion_week: date  # the last closed week
    completion: Completion | None  # None when nothing was due that week


class Milestone(BaseModel):
    id: str
    title: str
    due_date: date
    done: bool
    past_due: bool


class Rock(BaseModel):
    id: str
    title: str
    owner_id: str
    owner_name: str
    quarter: str
    status: RockStatus
    progress_percent: int
    milestones: list[Milestone]


class ScoreIn(BaseModel):
    value: Decimal  # NaN / Infinity are rejected (422)
