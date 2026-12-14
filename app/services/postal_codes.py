import asyncpg

from app import queries
from app.exceptions import NotFoundError
from app.services.towns import to_town


async def get(conn: asyncpg.Connection, postal_code: str) -> dict:
    rows = await conn.fetch(queries.TOWNS_BY_POSTAL_CODE, postal_code)
    if not rows:
        raise NotFoundError(f"Postal code {postal_code} not found")
    towns = [to_town(r) for r in rows]
    return {"postal_code": postal_code, "province": towns[0]["province"], "towns": towns}


async def streets(
    conn: asyncpg.Connection, postal_code: str, kind: str | None, limit: int, offset: int
) -> list[dict]:
    rows = await conn.fetch(queries.STREETS_BY_POSTAL_CODE, postal_code, kind, limit, offset)
    return [dict(r) for r in rows]
