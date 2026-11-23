from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

from app.core.config import DATABASE_URL

app = FastAPI(title="Ninety Regen")
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:3000"], allow_methods=["*"], allow_headers=["*"])
engine = create_async_engine(DATABASE_URL)


@app.get("/health")
async def health():
    return {"status": "ok"}


# TEMPORARY data viewer: unauthenticated, remove once auth + real endpoints exist.
async def _table_names(conn):
    r = await conn.execute(text(
        "select tablename from pg_tables where schemaname='public' and tablename<>'alembic_version' order by 1"))
    return [x[0] for x in r]


@app.get("/debug/tables")
async def debug_tables():
    async with engine.connect() as conn:
        return await _table_names(conn)


@app.get("/debug/tables/{name}")
async def debug_rows(name: str):
    async with engine.connect() as conn:
        if name not in await _table_names(conn):  # whitelist: name comes from pg, so the f-string is safe
            raise HTTPException(404, "unknown table")
        r = await conn.execute(text(f'select * from "{name}"'))
        return [dict(x) for x in r.mappings()]
