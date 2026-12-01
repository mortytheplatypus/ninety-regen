"""User data access: SQL only, no rules and no HTTP."""
from app.queries import QUERY


async def get_by_id(conn, user_id: str):
    return await conn.fetchrow(QUERY.DEPS.USER_BY_ID, user_id)


async def get_by_email(conn, email: str):
    return await conn.fetchrow(QUERY.AUTH.USER_BY_EMAIL, email)


async def names_by_company(conn, company_id: str) -> dict[str, str]:
    return {r["id"]: r["name"] for r in await conn.fetch(QUERY.TEAMS.USER_NAMES_BY_COMPANY, company_id)}


async def list_by_company(conn, company_id: str) -> list[dict]:
    return [dict(r) for r in await conn.fetch(QUERY.TEAMS.USERS_BY_COMPANY, company_id)]
