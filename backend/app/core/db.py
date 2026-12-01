"""One asyncpg pool for the app, opened and closed by the FastAPI lifespan."""
import asyncpg
from fastapi import Request

from app.core.config import DB_POOL_MAX, DB_POOL_MIN, PG_DSN


async def create_pool() -> asyncpg.Pool:
    return await asyncpg.create_pool(PG_DSN, min_size=DB_POOL_MIN, max_size=DB_POOL_MAX)


async def get_conn(request: Request):
    async with request.app.state.pool.acquire() as conn:
        yield conn
