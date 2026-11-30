from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import auth, issues, meetings, scorecard, teams, todos, ws
from app.db import create_pool


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.pool = await create_pool()
    yield
    await app.state.pool.close()


app = FastAPI(title="Ninety Regen", lifespan=lifespan)
# allow_credentials: the web app (another origin, same site) sends the session cookie with fetch(credentials: "include")
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:3000"], allow_credentials=True,
                   allow_methods=["*"], allow_headers=["*"])
app.include_router(auth.router)
app.include_router(teams.router)
app.include_router(scorecard.router)
app.include_router(issues.router)
app.include_router(todos.router)
app.include_router(meetings.router)
app.include_router(ws.router)


@app.get("/health")
async def health():
    return {"status": "ok"}

