"""One asyncpg pool for the app, opened and closed by the FastAPI lifespan."""
import asyncpg
from fastapi import Request

from app.core.config import DATABASE_URL

PG_DSN = DATABASE_URL.replace("+asyncpg", "")  # asyncpg wants a plain postgresql:// DSN


async def create_pool() -> asyncpg.Pool:
    return await asyncpg.create_pool(PG_DSN)


async def get_conn(request: Request):
    async with request.app.state.pool.acquire() as conn:
        yield conn
