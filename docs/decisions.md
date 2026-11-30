# Decision record

## Data model
Postgres, migrations 001 to 005. Rules live in constraints, not only in code: priority 1 to 5, an Issue is solved only with a note, `week_start` must be a Monday, rating 1 to 10, **one active meeting per team** (partial unique index), source columns both-or-none.

**Links to sources.** An Issue points at its origin through nullable columns on the Issue: `source_measurable_id` + `source_week_start`, `source_rock_id`, `source_todo_id`. A To-Do points at its Issue with `source_issue_id`. Every link is a **composite foreign key including `team_id`**, so a source in another team is rejected by the database. Alternative: one polymorphic `(source_type, source_id)` pair. It is smaller but cannot have real foreign keys or the partial unique index below. Cost of ours: a new kind of source needs a migration.

**Time.** Timestamps are `timestamptz` (UTC). Weeks and "today" are computed in `America/Chicago`; due dates are calendar dates. "Now" comes from one `Clock` (`APP_NOW`), never the system clock, and is passed into pure rule functions.

## API
REST under `/api`, resources as nouns, actions as sub-resource `POST`s (`/issues/{id}/solve`, `/meetings/{id}/advance`). `201` created, `200` existing, `204` no body; `401` not signed in, `403` team not allowed, `404` unknown, `409` state conflict, `422` validation. OpenAPI at `/docs`. Auth is a JWT in an HttpOnly SameSite=Lax cookie (or `Bearer`); a writes-only Origin check blocks cross-site requests, and the WebSocket handshake checks Origin too.

**Authorization is server-side**, one dependency per route kind (`team_reader`, `team_writer`, `issue_writer`, `todo_writer`, `meeting_reader`) plus a facilitator check; Observers are refused on every write. The server recomputes anything the client could fake (e.g. a cell's status before Make it an Issue).

## Real-time and meeting state
One WebSocket per team, server to client only. Events carry **full state**, never deltas: either the meeting state or "refetch these resources". On connect the server first sends the current meeting state, so late joins, refreshes and reconnects recover with no extra protocol; clients reconnect after 1 s and refetch everything.

**The server owns the timer.** A meeting stores the section start plus a timer line (`timer_anchor_seconds` at `timer_anchor_at`, then real time x `timer_speed`). Clients measure their clock offset once from `server_now` and render; they never advance a section, and an overrun section just shows as over time. Changing speed re-anchors at the current reading, so the timer never jumps. Tradeoff: the hub is in-process (one worker). Scaling out means Postgres LISTEN/NOTIFY or Redis fan-out.

## Duplicate-free Make it an Issue
The guarantee is a database index: `UNIQUE (source_measurable_id, source_week_start) WHERE solved_at IS NULL`. The route runs `INSERT ... ON CONFLICT DO NOTHING RETURNING id`; if nothing returns, it selects the existing open Issue (retrying a few times in case that one was just solved). A racing insert waits for the winner's commit, then conflicts, so ten parallel requests give one Issue (`201` once, `200` for the rest). No locks, no check-then-insert. Tested with a real connection pool.

**Deliberate deviation:** Issues from an off-track Rock or an unfinished To-Do have **no** uniqueness rule. A big goal is usually solved as several smaller Issues, and a late To-Do can have several causes. The server still checks the source qualifies (Rock off track, To-Do not done). If one Issue per source is wanted, it is one partial unique index per column.

## Past summaries stay unchanged
The summary is computed once when the meeting ends and **stored** (`meetings.summary`, jsonb); the API only serves the stored copy. Seeded meetings are snapshotted at seed time (`WHERE summary IS NULL`, so reruns never rewrite one). Later score edits, solves or To-Dos cannot change it. Known gap: it holds ids, so the page shows current names for those ids.
