import asyncpg

from app import queries
from app.exceptions import NotFoundError

REVERSE_RADIUS_KM = 20


def to_town(r) -> dict:
    return {
        "name": r["name"],
        "ine_code": r["ine_code"],
        "province": {"id": r["province_id"], "name": r["province_name"]},
        "lat": r["lat"],
        "lon": r["lon"],
        "postal_codes": list(r["postal_codes"]),
    }


def to_nearby_town(r) -> dict:
    return {**to_town(r), "distance_km": round(r["distance_km"], 2)}


async def in_province(
    conn: asyncpg.Connection, province_id: int, limit: int, offset: int
) -> tuple[list[dict], int]:
    """Return one page of towns in a province and the total number of towns."""
    rows = await conn.fetch(queries.TOWNS_BY_PROVINCE, province_id, limit, offset)
    total = await conn.fetchval(queries.COUNT_TOWNS_BY_PROVINCE, province_id)
    return [to_town(r) for r in rows], total


async def search(
    conn: asyncpg.Connection, q: str, province_id: int | None, limit: int, offset: int
) -> list[dict]:
    rows = await conn.fetch(queries.SEARCH_TOWNS, q, province_id, limit, offset)
    return [to_town(r) for r in rows]


async def autocomplete(conn: asyncpg.Connection, q: str, limit: int) -> list[dict]:
    rows = await conn.fetch(queries.AUTOCOMPLETE_TOWNS, q, limit)
    return [dict(r) for r in rows]


async def nearest(
    conn: asyncpg.Connection, lat: float, lon: float, limit: int, radius_km: float | None
) -> list[dict]:
    rows = await conn.fetch(queries.NEAREST_TOWNS, lat, lon, limit, radius_km)
    return [to_nearby_town(r) for r in rows]


async def in_bbox(
    conn: asyncpg.Connection,
    min_lat: float,
    min_lon: float,
    max_lat: float,
    max_lon: float,
    limit: int,
) -> tuple[list[dict], int]:
    """Return the towns inside a bounding box, larger towns first, and the total count."""
    args = (min_lat, min_lon, max_lat, max_lon)
    rows = await conn.fetch(queries.TOWNS_IN_BBOX, *args, limit)
    total = await conn.fetchval(queries.COUNT_TOWNS_IN_BBOX, *args)
    return [to_town(r) for r in rows], total


async def by_ine_code(conn: asyncpg.Connection, ine_code: str) -> dict:
    row = await conn.fetchrow(queries.TOWN_BY_INE, ine_code)
    if row is None:
        raise NotFoundError(f"Town {ine_code} not found")
    return to_town(row)


async def reverse(conn: asyncpg.Connection, lat: float, lon: float) -> dict:
    rows = await conn.fetch(queries.NEAREST_TOWNS, lat, lon, 1, REVERSE_RADIUS_KM)
    if not rows:
        raise NotFoundError(f"No town within {REVERSE_RADIUS_KM} km of this point")
    return to_nearby_town(rows[0])
