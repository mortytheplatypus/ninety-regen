"""Sign in / sign out. The JWT goes in an HttpOnly cookie, so page scripts can't read it (XSS can't steal it)."""
from fastapi import APIRouter, Depends, HTTPException, Response

from app.api.schemas import LoginIn, LoginOut
from app.auth import COOKIE, TOKEN_TTL_SECONDS, hash_password, make_token, verify_password
from app.db import get_conn

router = APIRouter(prefix="/api/auth", tags=["auth"])

# Checked when the email is unknown, so a wrong email takes as long as a wrong password (no account probing).
_DUMMY_HASH = hash_password("not-a-real-password")


@router.post("/login", response_model=LoginOut, summary="Sign in with email + password; sets the session cookie")
async def login(body: LoginIn, response: Response, conn=Depends(get_conn)):
    # shortcut: no rate limiting or lockout on failed sign-ins; add it before exposing this beyond a demo.
    user = await conn.fetchrow("SELECT id, name, role, password_hash FROM users WHERE lower(email) = lower($1)",
                               body.email)
    password_ok = verify_password(body.password, user["password_hash"] if user else _DUMMY_HASH)
    if not (user and password_ok):
        raise HTTPException(401, "wrong email or password")
    token = make_token(user["id"])
    # shortcut: no Secure flag so it works on http://localhost; set secure=True when served over HTTPS.
    response.set_cookie(COOKIE, token, max_age=TOKEN_TTL_SECONDS, httponly=True, samesite="lax", path="/")
    return {"access_token": token, "user": {"id": user["id"], "name": user["name"], "role": user["role"]}}


@router.post("/logout", status_code=204, response_class=Response, summary="Sign out (clears the session cookie)")
async def logout(response: Response):
    response.delete_cookie(COOKIE, path="/")
