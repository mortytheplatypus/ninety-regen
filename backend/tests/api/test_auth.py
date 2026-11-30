"""Email + password sign-in with a JWT session. Every seeded user's password is the demo one."""
import time

import jwt
import pytest

from app.auth import COOKIE, make_token, user_id_from_token
from app.core.config import JWT_SECRET
from seed.load import DEMO_PASSWORD


async def login(api, email="casey@acme.test", password=DEMO_PASSWORD):
    return await api.post("/api/auth/login", json={"email": email, "password": password})


async def test_login_sets_cookie_that_signs_in_later_requests(api):
    res = await login(api, email="  Casey@ACME.test ")  # trimmed, case-insensitive
    assert res.status_code == 200
    user = res.json()["user"]
    assert (user["id"], user["role"]) == ("u3", "team_member")
    cookie = res.headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=lax" in cookie

    assert (await api.get("/api/me")).json()["id"] == "u3"  # the client sends the cookie back

    assert (await api.post("/api/auth/logout")).status_code == 204
    assert (await api.get("/api/me")).status_code == 401


async def test_returned_token_works_as_bearer(api):
    token = (await login(api)).json()["access_token"]
    api.cookies.clear()
    assert (await api.get("/api/me", headers={"Authorization": f"Bearer {token}"})).json()["id"] == "u3"


@pytest.mark.parametrize("email, password", [
    ("casey@acme.test", "wrong"), ("nobody@acme.test", DEMO_PASSWORD), ("", DEMO_PASSWORD), ("casey@acme.test", ""),
])
async def test_bad_credentials(api, email, password):
    res = await login(api, email, password)
    assert res.status_code in (401, 422) and COOKIE not in res.headers.get("set-cookie", "")


async def test_user_without_password_cannot_sign_in(api, conn):
    await conn.execute("UPDATE users SET password_hash = NULL WHERE id = 'u3'")
    assert (await login(api)).status_code == 401


@pytest.mark.parametrize("token", [
    "garbage",
    jwt.encode({"sub": "u3", "exp": int(time.time()) - 1}, JWT_SECRET, algorithm="HS256"),  # expired
    jwt.encode({"sub": "u1", "exp": int(time.time()) + 60}, "someone-elses-secret", algorithm="HS256"),  # forged
    jwt.encode({"sub": "u3", "exp": int(time.time()) + 60}, JWT_SECRET, algorithm="HS512"),  # other algorithm
])
async def test_bad_tokens_are_401(api, token):
    assert (await api.get("/api/me", headers={"Authorization": f"Bearer {token}"})).status_code == 401
    api.cookies.set(COOKIE, token)
    assert (await api.get("/api/me")).status_code == 401


async def test_old_header_no_longer_signs_in(api):
    assert (await api.get("/api/me", headers={"X-User-Id": "u3"})).status_code == 401


def test_token_round_trip():
    assert user_id_from_token(make_token("u4")) == "u4"
