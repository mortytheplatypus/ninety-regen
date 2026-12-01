"""Email + password sign-in. The server issues a signed JWT (HS256), sent back in an HttpOnly cookie (browsers,
including the WebSocket handshake) or as `Authorization: Bearer` (API clients)."""
import hashlib
import hmac
import os
import time

import jwt

from app.core.config import JWT_SECRET

COOKIE = "ninety_token"  # the session cookie: holds the JWT
TOKEN_TTL_SECONDS = 12 * 3600
_SCRYPT = {"n": 2**14, "r": 8, "p": 1}


def hash_password(password: str) -> str:
    salt = os.urandom(16)

    return f"scrypt${salt.hex()}${hashlib.scrypt(password.encode(), salt=salt, **_SCRYPT).hex()}"


def verify_password(password: str, stored: str | None) -> bool:
    if not stored:
        return False

    _, salt, digest = stored.split("$")

    return hmac.compare_digest(hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), **_SCRYPT).hex(), digest)


def make_token(user_id: str) -> str:
    # Expiry uses the real clock, not APP_NOW
    return jwt.encode({"sub": user_id, "exp": int(time.time()) + TOKEN_TTL_SECONDS}, JWT_SECRET, algorithm="HS256")


def user_id_from_token(token: str | None) -> str | None:
    """The token's user id, or None if it's missing, tampered with or expired."""

    if not token:
        return None

    try:
        return jwt.decode(token, JWT_SECRET, algorithms=["HS256"])["sub"]
    except jwt.PyJWTError:
        return None
