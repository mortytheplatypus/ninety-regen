"""Shared names for values that appear in the seed data, the API and the rules report."""

# Measurable and Rock status
ON_TRACK = "on_track"
OFF_TRACK = "off_track"
PENDING = "pending"  # Measurable only: current week, no score yet
COMPLETE = "complete"  # Rock only

# Measurable goal types
AT_LEAST = "at_least"
AT_MOST = "at_most"
BETWEEN = "between"
EXACTLY = "exactly"

# User roles (company-wide)
ADMIN = "admin"
TEAM_MEMBER = "team_member"
OBSERVER = "observer"

# To-Do completion target, in percent
TODO_TARGET_PERCENT = 90
# A To-Do added to an Issue is due this many days after today (company calendar)
TODO_DUE_DAYS = 7

PERCENT_MAX = 100

# Level 10 Meeting agenda, in order, with each section's time box in minutes
SCORECARD = "scorecard"
IDS = "ids"
CONCLUDE = "conclude"
SECTION_MINUTES = {SCORECARD: 5, IDS: 60, CONCLUDE: 10}
TIMER_SPEEDS = (1, 10, 60, 120)  # demo speed-ups of a meeting's timer; keep in step with migration 004's CHECK
