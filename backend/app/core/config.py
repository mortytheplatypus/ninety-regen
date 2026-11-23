import os
from datetime import datetime

APP_NOW = datetime.fromisoformat(os.getenv("APP_NOW", "2026-11-11T15:00:00Z").replace("Z", "+00:00"))
APP_CLOCK = os.getenv("APP_CLOCK", "frozen")  # "frozen" | "live"
COMPANY_TZ = "America/Chicago"

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql+asyncpg://ninety:ninety@localhost:5432/ninety")
