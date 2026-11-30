from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from app.api import issues, meetings, scorecard, teams, todos, ws
from app.db import create_pool, get_conn


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.pool = await create_pool()
    yield
    await app.state.pool.close()


app = FastAPI(title="Ninety Regen", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:3000"], allow_methods=["*"], allow_headers=["*"])
app.include_router(teams.router)
app.include_router(scorecard.router)
app.include_router(issues.router)
app.include_router(todos.router)
app.include_router(meetings.router)
app.include_router(ws.router)


@app.get("/health")
async def health():
    return {"status": "ok"}


# TEMPORARY data viewer: unauthenticated, remove once auth + real endpoints exist.
async def _table_names(conn):
    rows = await conn.fetch(
        "select tablename from pg_tables where schemaname='public' and tablename<>'alembic_version' order by 1")
    return [r["tablename"] for r in rows]


@app.get("/debug/tables")
async def debug_tables(conn=Depends(get_conn)):
    return await _table_names(conn)


@app.get("/debug/tables/{name}")
async def debug_rows(name: str, conn=Depends(get_conn)):
    if name not in await _table_names(conn):  # whitelist: name comes from pg, so the f-string is safe
        raise HTTPException(404, "unknown table")
    return [dict(r) for r in await conn.fetch(f'select * from "{name}"')]
