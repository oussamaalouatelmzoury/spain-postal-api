from typing import Annotated, Literal

import asyncpg
from fastapi import APIRouter, Depends, HTTPException, Path, Query

from app import db, queries
from app.rate_limit import rate_limit
from app.schemas import NearbyTown, PostalCode, Province, Street, Suggestion, Town

router = APIRouter(prefix="/v1", dependencies=[Depends(rate_limit)])


async def get_conn():
    async with db.pool.acquire() as conn:
        yield conn


Conn = Annotated[asyncpg.Connection, Depends(get_conn)]


def to_town(r: asyncpg.Record) -> dict:
    return {
        "name": r["name"],
        "ine_code": r["ine_code"],
        "province": {"id": r["province_id"], "name": r["province_name"]},
        "lat": r["lat"],
        "lon": r["lon"],
        "postal_codes": list(r["postal_codes"]),
    }


# --- Provinces ---------------------------------------------------------------


@router.get("/provinces", response_model=list[Province], tags=["provinces"])
async def list_provinces(conn: Conn):
    rows = await conn.fetch(queries.PROVINCES)
    return [{"id": r["province_id"], "name": r["name"]} for r in rows]


@router.get("/provinces/{province_id}/towns", response_model=list[Town], tags=["provinces"])
async def towns_in_province(conn: Conn, province_id: Annotated[int, Path(ge=1, le=52)]):
    rows = await conn.fetch(queries.TOWNS_BY_PROVINCE, province_id)
    return [to_town(r) for r in rows]


# --- Postal codes ------------------------------------------------------------


@router.get("/postal-codes/{postal_code}", response_model=PostalCode, tags=["postal codes"])
async def get_postal_code(conn: Conn, postal_code: Annotated[str, Path(pattern=r"^\d{5}$")]):
    rows = await conn.fetch(queries.TOWNS_BY_POSTAL_CODE, postal_code)
    if not rows:
        raise HTTPException(404, f"Postal code {postal_code} not found")

    towns = [to_town(r) for r in rows]
    return {"postal_code": postal_code, "province": towns[0]["province"], "towns": towns}


@router.get(
    "/postal-codes/{postal_code}/streets", response_model=list[Street], tags=["postal codes"]
)
async def streets_in_postal_code(
    conn: Conn,
    postal_code: Annotated[str, Path(pattern=r"^\d{5}$")],
    kind: Literal["street", "locality"] | None = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
):
    rows = await conn.fetch(queries.STREETS_BY_POSTAL_CODE, postal_code, kind, limit, offset)
    return [dict(r) for r in rows]


# --- Towns (fixed paths first, {ine_code} last) ------------------------------


@router.get("/autocomplete", response_model=list[Suggestion], tags=["towns"])
async def autocomplete(
    conn: Conn,
    q: Annotated[str, Query(min_length=2, max_length=50)],
    limit: Annotated[int, Query(ge=1, le=10)] = 5,
):
    rows = await conn.fetch(queries.AUTOCOMPLETE_TOWNS, q, limit)
    return [dict(r) for r in rows]


@router.get("/towns/search", response_model=list[Town], tags=["towns"])
async def search_towns(
    conn: Conn,
    q: Annotated[str, Query(min_length=2, max_length=100)],
    province_id: Annotated[int | None, Query(ge=1, le=52)] = None,
    limit: Annotated[int, Query(ge=1, le=50)] = 10,
):
    rows = await conn.fetch(queries.SEARCH_TOWNS, q, province_id, limit)
    return [to_town(r) for r in rows]


@router.get("/towns/nearest", response_model=list[NearbyTown], tags=["towns"])
async def nearest_towns(
    conn: Conn,
    lat: Annotated[float, Query(ge=27, le=44)],
    lon: Annotated[float, Query(ge=-19, le=5)],
    limit: Annotated[int, Query(ge=1, le=50)] = 5,
    radius_km: Annotated[float | None, Query(gt=0, le=200)] = None,
):
    rows = await conn.fetch(queries.NEAREST_TOWNS, lat, lon, limit, radius_km)
    return [{**to_town(r), "distance_km": round(r["distance_km"], 2)} for r in rows]


@router.get("/towns/{ine_code}", response_model=Town, tags=["towns"])
async def get_town(conn: Conn, ine_code: Annotated[str, Path(pattern=r"^\d{11}$")]):
    row = await conn.fetchrow(queries.TOWN_BY_INE, ine_code)
    if row is None:
        raise HTTPException(404, f"Town {ine_code} not found")
    return to_town(row)


# --- Streets -----------------------------------------------------------------


@router.get("/streets/search", response_model=list[Street], tags=["streets"])
async def search_streets(
    conn: Conn,
    q: Annotated[str, Query(min_length=2, max_length=100)],
    city: Annotated[str | None, Query(min_length=2, max_length=100)] = None,
    limit: Annotated[int, Query(ge=1, le=50)] = 10,
):
    rows = await conn.fetch(queries.SEARCH_STREETS, q, city, limit)
    return [dict(r) for r in rows]


# --- Geo ---------------------------------------------------------------------


@router.get("/reverse", response_model=NearbyTown, tags=["geo"])
async def reverse_geocode(
    conn: Conn,
    lat: Annotated[float, Query(ge=27, le=44)],
    lon: Annotated[float, Query(ge=-19, le=5)],
):
    rows = await conn.fetch(queries.NEAREST_TOWNS, lat, lon, 1, 20)
    if not rows:
        raise HTTPException(404, "No town within 20 km of this point")

    r = rows[0]
    return {**to_town(r), "distance_km": round(r["distance_km"], 2)}
