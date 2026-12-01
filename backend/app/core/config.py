import os
from datetime import datetime
from urllib.parse import quote_plus

from dotenv import load_dotenv

load_dotenv()

APP_NOW = datetime.fromisoformat(os.getenv("APP_NOW", "2026-11-11T15:00:00Z").replace("Z", "+00:00"))
APP_CLOCK = os.getenv("APP_CLOCK", "frozen")  # "frozen" | "live"
COMPANY_TZ = "America/Chicago"

def require_env(variable_name: str) -> str:
    value = os.getenv(variable_name)

    if not value:
        raise RuntimeError(f"{variable_name} is not set. Add it to .env (see .env.example).")

    return value

DB_USER = require_env("DB_USER")
DB_PASSWORD = require_env("DB_PASSWORD")
DB_HOST = require_env("DB_HOST")
DB_PORT = require_env("DB_PORT")
DB_NAME = require_env("DB_NAME")
JWT_SECRET = require_env("JWT_SECRET")
CORS_ORIGINS = [o.strip() for o in os.getenv("CORS_ORIGINS", "http://localhost:3000").split(",") if o.strip()]

DB_POOL_MIN = int(os.getenv("DB_POOL_MIN", "2"))
DB_POOL_MAX = int(os.getenv("DB_POOL_MAX", "10"))

# quote_plus so passwords containing @ : / % etc. don't break the URL
# PG_DSN: plain DSN for raw asyncpg (app pool, report, seed, tests).
PG_DSN = (
    f"postgresql://{quote_plus(DB_USER)}:{quote_plus(DB_PASSWORD)}"
    f"@{DB_HOST}:{DB_PORT}/{DB_NAME}"
)

# DATABASE_URL: SQLAlchemy URL for Alembic; "+asyncpg" tells SQLAlchemy which driver to use.
DATABASE_URL = PG_DSN.replace("postgresql://", "postgresql+asyncpg://", 1)
