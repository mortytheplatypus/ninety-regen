import os

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql+asyncpg://ninety:ninety@localhost:5432/ninety")
