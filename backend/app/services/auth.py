"""Sign-in logic. Raises ServiceError, never HTTPException."""
from app.auth import hash_password, make_token, verify_password
from app.errors import ErrorKind, ServiceError
from app.repositories import users as users_repo

_DUMMY_HASH = hash_password("not-a-real-password")  # verified when the email is unknown, so timing doesn't leak it


async def login(conn, email: str, password: str) -> tuple[str, dict]:
    """(token, public user) for a correct email and password."""

    user = await users_repo.get_by_email(conn, email)

    password_ok = verify_password(password, user["password_hash"] if user else _DUMMY_HASH)

    if not (user and password_ok):
        raise ServiceError(ErrorKind.UNAUTHENTICATED, "wrong email or password")

    return make_token(user["id"]), {"id": user["id"], "name": user["name"], "role": user["role"]}
