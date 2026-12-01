"""Sign in / sign out. The JWT goes in an HttpOnly cookie, so page scripts can't read it (XSS can't steal it)."""
from fastapi import APIRouter, Depends, Response

from app.auth import COOKIE, TOKEN_TTL_SECONDS
from app.core.db import get_conn
from app.schemas import LoginIn, LoginOut
from app.services import auth as auth_service

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post(
    "/login",
    response_model=LoginOut,
    summary="Sign in with email + password; sets the session cookie",
)
async def login(
    body: LoginIn,
    response: Response,
    conn=Depends(get_conn),
):
    token, user = await auth_service.login(conn, body.email, body.password)

    response.set_cookie(COOKIE, token, max_age=TOKEN_TTL_SECONDS, httponly=True, samesite="lax", path="/")

    return {"access_token": token, "user": user}


@router.post(
    "/logout",
    status_code=204,
    response_class=Response,
    summary="Sign out (clears the session cookie)",
)
async def logout(response: Response):
    response.delete_cookie(COOKIE, path="/")
