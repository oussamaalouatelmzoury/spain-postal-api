import asyncpg

from app import queries


async def search(conn: asyncpg.Connection, q: str, city: str | None, limit: int) -> list[dict]:
    rows = await conn.fetch(queries.SEARCH_STREETS, q, city, limit)
    return [dict(r) for r in rows]
