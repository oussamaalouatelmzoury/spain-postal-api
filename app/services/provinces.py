import asyncpg

from app import queries


async def list_all(conn: asyncpg.Connection) -> list[dict]:
    rows = await conn.fetch(queries.PROVINCES)
    return [{"id": r["province_id"], "name": r["name"]} for r in rows]
