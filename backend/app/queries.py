"""Every SQL string the app runs, grouped by the API that uses it. Values are always $n parameters, never formatted in."""


class QUERY:
    """Namespaces by API: QUERY.<API>.<NAME>."""

    class DEPS:
        """Shared request dependencies (app/deps.py)"""

        USER_BY_ID = "SELECT id, company_id, name, email, role FROM users WHERE id = $1"

        TEAM_ACCESS = (
            "SELECT t.company_id, EXISTS (SELECT 1 FROM team_memberships m "
            "  WHERE m.team_id = t.id AND m.user_id = $2) AS is_member "
            "FROM teams t WHERE t.id = $1"
        )

        ISSUE_FOR_WRITE = "SELECT id, team_id, solved_at FROM issues WHERE id = $1"

        TODO_FOR_WRITE = "SELECT id, team_id FROM todos WHERE id = $1"

        MEETING_BY_ID = "SELECT * FROM meetings WHERE id = $1"

    class AUTH:
        """Auth (app/routers/auth.py)"""

        USER_BY_EMAIL = "SELECT id, name, role, password_hash FROM users WHERE lower(email) = lower($1)"

    class TEAMS:
        """Teams: reads (app/routers/teams.py)"""

        USER_NAMES_BY_COMPANY = "SELECT id, name FROM users WHERE company_id = $1"

        USERS_BY_COMPANY = "SELECT id, name, role FROM users WHERE company_id = $1 ORDER BY id"

        TEAMS_BY_COMPANY = "SELECT id, name FROM teams WHERE company_id = $1 ORDER BY name"

        TEAMS_BY_MEMBER = (
            "SELECT t.id, t.name FROM teams t JOIN team_memberships m ON m.team_id = t.id "
            "WHERE m.user_id = $1 ORDER BY t.name"
        )

        TEAM_MEMBERS = (
            "SELECT u.id, u.name, u.role FROM users u JOIN team_memberships m ON m.user_id = u.id "
            "WHERE m.team_id = $1 ORDER BY u.name"
        )

    class SCORECARD:
        """Scorecard (app/routers/scorecard.py)"""

        MEASURABLE_ON_TEAM = "SELECT 1 FROM measurables WHERE id = $1 AND team_id = $2"

        SCORE_UPSERT = (
            "INSERT INTO measurable_scores VALUES ($1, $2, $3) "
            "ON CONFLICT (measurable_id, week_start) DO UPDATE SET value = EXCLUDED.value"
        )

        SCORE_DELETE = "DELETE FROM measurable_scores WHERE measurable_id = $1 AND week_start = $2"

        MEASURABLE_GOAL = "SELECT name, goal_type, goal_value, goal_min, goal_max FROM measurables WHERE id = $1"

        SCORE_VALUE = "SELECT value FROM measurable_scores WHERE measurable_id = $1 AND week_start = $2"

        # Duplicate-free: the partial unique index allows one unsolved Issue per cell; the loser of a race gets no row.
        ISSUE_INSERT_FROM_CELL = (
            "INSERT INTO issues (id, team_id, title, owner_id, created_at, source_measurable_id, source_week_start) "
            "VALUES ($1, $2, $3, $4, $5, $6, $7) "
            "ON CONFLICT (source_measurable_id, source_week_start) "
            "WHERE solved_at IS NULL AND source_measurable_id IS NOT NULL DO NOTHING RETURNING id"
        )

        ISSUE_OPEN_FOR_CELL = (
            "SELECT id FROM issues WHERE source_measurable_id = $1 AND source_week_start = $2 AND solved_at IS NULL"
        )

    class ISSUES:
        """Issues (app/routers/issues.py)"""

        INSERT = (
            "INSERT INTO issues (id, team_id, title, owner_id, priority, created_at) VALUES ($1, $2, $3, $4, $5, $6)"
        )

        INSERT_FROM_ROCK = (
            "INSERT INTO issues (id, team_id, title, owner_id, created_at, source_rock_id) VALUES ($1, $2, $3, $4, $5, $6)"
        )

        INSERT_FROM_TODO = (
            "INSERT INTO issues (id, team_id, title, owner_id, created_at, source_todo_id) VALUES ($1, $2, $3, $4, $5, $6)"
        )

        TODO_TITLE_AND_DONE = "SELECT title, done_at FROM todos WHERE id = $1"

        SET_PRIORITY = "UPDATE issues SET priority = $2 WHERE id = $1 AND solved_at IS NULL RETURNING id"

        SOLVE = (
            "UPDATE issues SET solved_at = $2, resolution_note = $3 WHERE id = $1 AND solved_at IS NULL RETURNING id"
        )

    class TODOS:
        """To-Dos (app/routers/todos.py)"""

        OWNER_ELIGIBLE = (
            "SELECT 1 FROM users u JOIN team_memberships m ON m.user_id = u.id "
            "WHERE m.team_id = $1 AND u.id = $2 AND u.role <> $3"
        )

        INSERT = (
            "INSERT INTO todos (id, team_id, title, owner_id, due_date, source_issue_id, created_at) "
            "VALUES ($1, $2, $3, $4, $5, $6, $7)"
        )

        MARK_DONE = "UPDATE todos SET done_at = coalesce(done_at, $2) WHERE id = $1"

        UNDO_DONE = "UPDATE todos SET done_at = NULL WHERE id = $1"

    class MEETINGS:
        """Meetings (app/routers/meetings.py)"""

        ATTENDEES = (
            "SELECT u.id, u.name, u.role FROM meeting_attendees a JOIN users u ON u.id = a.user_id "
            "WHERE a.meeting_id = $1 ORDER BY u.name"
        )

        RATINGS = "SELECT user_id, rating FROM meeting_ratings WHERE meeting_id = $1 ORDER BY user_id"

        NEW_TODOS = (
            "SELECT t.id, t.title, u.name AS owner_name FROM todos t JOIN users u ON u.id = t.owner_id "
            "WHERE t.team_id = $1 AND t.created_at >= $2 ORDER BY t.created_at, t.id"
        )

        ACTIVE_ID = "SELECT id FROM meetings WHERE team_id = $1 AND ended_at IS NULL"

        ENDED = (
            "SELECT id, started_at, ended_at FROM meetings "
            "WHERE team_id = $1 AND ended_at IS NOT NULL ORDER BY ended_at DESC, id"
        )

        INSERT = (
            "INSERT INTO meetings (id, team_id, facilitator_id, current_section, section_started_at, started_at) "
            "VALUES ($1, $2, $3, $4, $5, $5)"
        )

        ATTENDEE_INSERT = "INSERT INTO meeting_attendees VALUES ($1, $2)"

        ATTENDEE_INSERT_IF_NEW = "INSERT INTO meeting_attendees VALUES ($1, $2) ON CONFLICT DO NOTHING"

        ATTENDEE_EXISTS = "SELECT 1 FROM meeting_attendees WHERE meeting_id = $1 AND user_id = $2"

        ADVANCE = (
            "UPDATE meetings SET current_section = $2, section_started_at = $3, "
            "timer_anchor_at = NULL, timer_anchor_seconds = 0 WHERE id = $1"
        )

        SET_SPEED = (
            "UPDATE meetings SET timer_speed = $2, timer_anchor_at = $3, timer_anchor_seconds = $4 "
            "WHERE id = $1"
        )

        RATING_UPSERT = (
            "INSERT INTO meeting_ratings VALUES ($1, $2, $3) "
            "ON CONFLICT (meeting_id, user_id) DO UPDATE SET rating = EXCLUDED.rating"
        )

        END = "UPDATE meetings SET ended_at = $2 WHERE id = $1 AND ended_at IS NULL RETURNING id"

        STORE_SUMMARY = "UPDATE meetings SET summary = $2::jsonb WHERE id = $1"

    class LOADER:
        """Team data loader (app/repositories/teams.py: load_team)"""

        MEASURABLES = "SELECT * FROM measurables WHERE team_id = $1 ORDER BY id"

        SCORES = (
            "SELECT s.measurable_id, s.week_start, s.value FROM measurable_scores s "
            "JOIN measurables m ON m.id = s.measurable_id WHERE m.team_id = $1"
        )

        ROCKS = "SELECT id, team_id, title, owner_id, quarter, status FROM rocks WHERE team_id = $1 ORDER BY id"

        MILESTONES = (
            "SELECT ms.id, ms.rock_id, ms.title, ms.due_date, ms.done FROM milestones ms "
            "JOIN rocks r ON r.id = ms.rock_id WHERE r.team_id = $1 ORDER BY ms.id"
        )

        ISSUES = (
            "SELECT i.*, k.title AS source_rock_title, t.title AS source_todo_title FROM issues i "
            "LEFT JOIN rocks k ON k.id = i.source_rock_id LEFT JOIN todos t ON t.id = i.source_todo_id "
            "WHERE i.team_id = $1 ORDER BY i.id"
        )

        TODOS = (
            "SELECT id, team_id, title, owner_id, due_date, done_at, source_issue_id, created_at "
            "FROM todos WHERE team_id = $1 ORDER BY id"
        )

        RATINGS = (
            "SELECT mr.meeting_id, mr.user_id, mr.rating FROM meeting_ratings mr "
            "JOIN meetings m ON m.id = mr.meeting_id WHERE m.team_id = $1 ORDER BY mr.user_id"
        )

        ENDED_MEETINGS = (
            "SELECT m.id, m.team_id, m.facilitator_id, m.started_at, m.ended_at, "
            "  coalesce((SELECT array_agg(a.user_id ORDER BY a.user_id) FROM meeting_attendees a "
            "            WHERE a.meeting_id = m.id), '{}') AS attendee_ids "
            "FROM meetings m WHERE m.team_id = $1 AND m.ended_at IS NOT NULL ORDER BY m.id"
        )

    class REPORT:
        """Rules report (app/report.py)"""

        ALL_TEAM_IDS = "SELECT id FROM teams ORDER BY id"
