"""Request and response shapes for the REST API. Dates are company-time calendar dates; datetimes are UTC."""
from datetime import date, datetime
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import BaseModel, Field, StringConstraints

from app.rules.constants import (
    ADMIN, AT_LEAST, AT_MOST, BETWEEN, COMPLETE, CONCLUDE, EXACTLY, IDS, OBSERVER, OFF_TRACK, ON_TRACK, PENDING,
    SCORECARD, TEAM_MEMBER, TIMER_SPEEDS,
)

MeasurableStatus = Literal[ON_TRACK, OFF_TRACK, PENDING]
RockStatus = Literal[ON_TRACK, OFF_TRACK, COMPLETE]
Role = Literal[ADMIN, TEAM_MEMBER, OBSERVER]
GoalType = Literal[AT_LEAST, AT_MOST, BETWEEN, EXACTLY]
Section = Literal[SCORECARD, IDS, CONCLUDE]


class TeamRef(BaseModel):
    id: str
    name: str


class Me(BaseModel):
    id: str
    name: str
    email: str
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


class RockSource(BaseModel):
    rock_id: str
    rock_title: str


class TodoSource(BaseModel):
    todo_id: str
    todo_title: str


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
    source_rock: RockSource | None
    source_todo: TodoSource | None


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


Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]
Priority = Annotated[int, Field(ge=1, le=5)]


class Created(BaseModel):
    id: str


class IssueIn(BaseModel):
    title: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
    priority: Priority | None = None


class MakeIssueIn(BaseModel):
    title: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)] | None = None  # None: the default title


class IssuePriorityIn(BaseModel):
    priority: Priority | None  # required; null clears it


class SolveIn(BaseModel):
    note: Text


class TodoIn(BaseModel):
    title: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
    owner_id: str


class Rating(BaseModel):
    user_id: str
    rating: int


class NewTodo(BaseModel):
    id: str
    title: str
    owner_name: str


class MeetingState(BaseModel):
    """Everything an attendee's screen needs. The client derives the timer from
    timer_anchor_seconds + (its clock - server_now offset - timer_anchor_at) x timer_speed, so all screens agree."""
    id: str
    team_id: str
    facilitator_id: str
    started_at: datetime
    section: Section
    section_started_at: datetime
    timer_speed: int  # the timer runs at this multiple of real time (demo speed-up; 1 = real time)
    timer_anchor_at: datetime  # the timer reads timer_anchor_seconds at this instant, then runs at timer_speed
    timer_anchor_seconds: float
    server_now: datetime
    section_seconds: dict[Section, int]  # each section's time box
    over_time: bool  # the current section has run past its time box (it never auto-advances)
    attendees: list[Member]
    ratings: list[Rating]
    new_todos: list[NewTodo]  # To-Dos created since the meeting started


class EndedMeeting(BaseModel):
    id: str
    started_at: datetime
    ended_at: datetime


class MeetingSummary(BaseModel):
    scorecard_week: date  # the last closed week at the meeting's start
    measurable_status: dict[str, MeasurableStatus]
    issues_solved: list[str]
    todos_created: list[str]
    attendee_ids: list[str]
    rating: float | None


class AdvanceIn(BaseModel):
    section: Section


class SpeedIn(BaseModel):
    speed: Literal[*TIMER_SPEEDS]


class RatingIn(BaseModel):
    rating: Annotated[int, Field(ge=1, le=10)]


class LoginIn(BaseModel):
    email: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=320)]
    password: Annotated[str, StringConstraints(min_length=1, max_length=200)]


class LoginOut(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"
    user: Member
