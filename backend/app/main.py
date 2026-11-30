from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api import auth, issues, meetings, scorecard, teams, todos, ws
from app.core.config import CORS_ORIGINS
from app.db import create_pool
from app.deps import origin_allowed


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.pool = await create_pool()
    yield
    await app.state.pool.close()


app = FastAPI(title="Ninety Regen", lifespan=lifespan)
# allow_credentials: the web app (another origin, same site) sends the session cookie with fetch(credentials: "include")
app.add_middleware(CORSMiddleware, allow_origins=CORS_ORIGINS, allow_credentials=True,
                   allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"], allow_headers=["Content-Type", "Authorization"])


@app.middleware("http")
async def refuse_foreign_writes(request: Request, call_next):
    """CSRF guard. CORS only stops a foreign page *reading* responses; a same-site page on another port or subdomain
    could still *send* a body-less POST (end meeting, mark done) with the cookie attached. Browsers always send
    Origin on such requests."""
    if request.method not in ("GET", "HEAD", "OPTIONS") and not origin_allowed(request):
        return JSONResponse({"detail": "origin not allowed"}, status_code=403)
    return await call_next(request)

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

