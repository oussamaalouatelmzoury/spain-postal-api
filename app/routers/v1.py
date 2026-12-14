from typing import Annotated, Literal

import asyncpg
from fastapi import APIRouter, Depends, HTTPException, Path, Query

from app import db, queries
from app.geojson import GEOJSON_RESPONSE, geojson_response
from app.rate_limit import rate_limit
from app.schemas import NearbyTown, PostalCode, Province, Street, Suggestion, Town

RATE_LIMITED = {429: {"description": "Rate limit exceeded: 60 requests per minute per IP"}}

router = APIRouter(prefix="/v1", dependencies=[Depends(rate_limit)], responses=RATE_LIMITED)


# --- Reusable parameters -----------------------------------------------------

PostalCodeParam = Annotated[
    str, Path(pattern=r"^\d{5}$", description="5-digit Spanish postal code.", examples=["46001"])
]
ProvinceIdParam = Annotated[
    int, Path(ge=1, le=52, description="Province number, from 1 to 52.", examples=[46])
]
IneCodeParam = Annotated[
    str,
    Path(
        pattern=r"^\d{11}$", description="11-digit INE municipality code.", examples=["46250000000"]
    ),
]
LatParam = Annotated[
    float,
    Query(
        ge=27, le=44, description="Latitude in Spain (Canary Islands included).", examples=[39.4699]
    ),
]
LonParam = Annotated[
    float,
    Query(
        ge=-19,
        le=5,
        description="Longitude in Spain (Canary Islands included).",
        examples=[-0.3763],
    ),
]
FormatParam = Annotated[
    Literal["json", "geojson"],
    Query(alias="format", description="`geojson` returns a GeoJSON FeatureCollection."),
]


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


@router.get(
    "/provinces", response_model=list[Province], tags=["provinces"], summary="List provinces"
)
async def list_provinces(conn: Conn):
    """Return the 52 Spanish provinces, sorted by name."""
    rows = await conn.fetch(queries.PROVINCES)
    return [{"id": r["province_id"], "name": r["name"]} for r in rows]


@router.get(
    "/provinces/{province_id}/towns",
    response_model=list[Town],
    tags=["provinces"],
    summary="Towns in a province",
    responses=GEOJSON_RESPONSE,
)
async def towns_in_province(conn: Conn, province_id: ProvinceIdParam, fmt: FormatParam = "json"):
    """Return every town in a province, sorted by name, with its postal codes."""
    rows = await conn.fetch(queries.TOWNS_BY_PROVINCE, province_id)
    towns = [to_town(r) for r in rows]
    if fmt == "geojson":
        return geojson_response(towns)
    return towns


# --- Postal codes ------------------------------------------------------------


@router.get(
    "/postal-codes/{postal_code}",
    response_model=PostalCode,
    tags=["postal codes"],
    summary="Look up a postal code",
    responses={404: {"description": "Postal code not found"}},
)
async def get_postal_code(conn: Conn, postal_code: PostalCodeParam):
    """Return the province and every town covered by a postal code.

    A postal code can cover several towns, and each town lists all its postal codes.
    """
    rows = await conn.fetch(queries.TOWNS_BY_POSTAL_CODE, postal_code)
    if not rows:
        raise HTTPException(404, f"Postal code {postal_code} not found")

    towns = [to_town(r) for r in rows]
    return {"postal_code": postal_code, "province": towns[0]["province"], "towns": towns}


@router.get(
    "/postal-codes/{postal_code}/streets",
    response_model=list[Street],
    tags=["postal codes"],
    summary="Streets in a postal code",
)
async def streets_in_postal_code(
    conn: Conn,
    postal_code: PostalCodeParam,
    kind: Annotated[
        Literal["street", "locality"] | None,
        Query(description="Only streets (in a city) or only localities (villages, hamlets)."),
    ] = None,
    limit: Annotated[int, Query(ge=1, le=200, description="Page size.")] = 50,
    offset: Annotated[int, Query(ge=0, description="Number of results to skip.")] = 0,
):
    """Return the streets and localities in a postal code, sorted by name and paginated."""
    rows = await conn.fetch(queries.STREETS_BY_POSTAL_CODE, postal_code, kind, limit, offset)
    return [dict(r) for r in rows]


# --- Towns (fixed paths first, {ine_code} last) ------------------------------


@router.get(
    "/autocomplete",
    response_model=list[Suggestion],
    tags=["towns"],
    summary="Autocomplete town names",
)
async def autocomplete(
    conn: Conn,
    q: Annotated[
        str,
        Query(
            min_length=2,
            max_length=50,
            description="Start of a town name. Accents and case are ignored.",
            examples=["val"],
        ),
    ],
    limit: Annotated[int, Query(ge=1, le=10, description="Maximum suggestions.")] = 5,
):
    """Suggest towns whose name starts with `q`, larger towns first.

    Lightweight response, meant to be called on every keystroke of a search box.
    """
    rows = await conn.fetch(queries.AUTOCOMPLETE_TOWNS, q, limit)
    return [dict(r) for r in rows]


@router.get(
    "/towns/search",
    response_model=list[Town],
    tags=["towns"],
    summary="Search towns by name",
    responses=GEOJSON_RESPONSE,
)
async def search_towns(
    conn: Conn,
    q: Annotated[
        str,
        Query(
            min_length=2,
            max_length=100,
            description="Town name. Accents and case are ignored and typos are tolerated.",
            examples=["valencia"],
        ),
    ],
    province_id: Annotated[
        int | None, Query(ge=1, le=52, description="Only towns in this province.")
    ] = None,
    limit: Annotated[int, Query(ge=1, le=50, description="Maximum results.")] = 10,
    fmt: FormatParam = "json",
):
    """Fuzzy search: exact matches first, then names starting with `q`, then the most similar."""
    rows = await conn.fetch(queries.SEARCH_TOWNS, q, province_id, limit)
    towns = [to_town(r) for r in rows]
    if fmt == "geojson":
        return geojson_response(towns)
    return towns


@router.get(
    "/towns/nearest",
    response_model=list[NearbyTown],
    tags=["towns"],
    summary="Nearest towns to a point",
    responses=GEOJSON_RESPONSE,
)
async def nearest_towns(
    conn: Conn,
    lat: LatParam,
    lon: LonParam,
    limit: Annotated[int, Query(ge=1, le=50, description="Maximum results.")] = 5,
    radius_km: Annotated[
        float | None, Query(gt=0, le=200, description="Only towns within this distance, in km.")
    ] = None,
    fmt: FormatParam = "json",
):
    """Return the closest towns to a coordinate, nearest first, with the distance in km."""
    rows = await conn.fetch(queries.NEAREST_TOWNS, lat, lon, limit, radius_km)
    towns = [{**to_town(r), "distance_km": round(r["distance_km"], 2)} for r in rows]
    if fmt == "geojson":
        return geojson_response(towns)
    return towns


@router.get(
    "/towns/{ine_code}",
    response_model=Town,
    tags=["towns"],
    summary="Town by INE code",
    responses={404: {"description": "Town not found"}},
)
async def get_town(conn: Conn, ine_code: IneCodeParam):
    """Return a town by its official INE (Spanish statistics office) code."""
    row = await conn.fetchrow(queries.TOWN_BY_INE, ine_code)
    if row is None:
        raise HTTPException(404, f"Town {ine_code} not found")
    return to_town(row)


# --- Streets -----------------------------------------------------------------


@router.get(
    "/streets/search", response_model=list[Street], tags=["streets"], summary="Search streets"
)
async def search_streets(
    conn: Conn,
    q: Annotated[
        str,
        Query(
            min_length=2,
            max_length=100,
            description="Street name. Accents and case are ignored and typos are tolerated.",
            examples=["gran via"],
        ),
    ],
    city: Annotated[
        str | None,
        Query(
            min_length=2,
            max_length=100,
            description="Only streets in this city.",
            examples=["madrid"],
        ),
    ] = None,
    limit: Annotated[int, Query(ge=1, le=50, description="Maximum results.")] = 10,
):
    """Fuzzy search over 156,510 streets and localities, with their postal codes."""
    rows = await conn.fetch(queries.SEARCH_STREETS, q, city, limit)
    return [dict(r) for r in rows]


# --- Geo ---------------------------------------------------------------------


@router.get(
    "/reverse",
    response_model=NearbyTown,
    tags=["geo"],
    summary="Reverse geocode a coordinate",
    responses={404: {"description": "No town within 20 km"}},
)
async def reverse_geocode(conn: Conn, lat: LatParam, lon: LonParam):
    """Return the town at a coordinate: the nearest one within 20 km."""
    rows = await conn.fetch(queries.NEAREST_TOWNS, lat, lon, 1, 20)
    if not rows:
        raise HTTPException(404, "No town within 20 km of this point")

    r = rows[0]
    return {**to_town(r), "distance_km": round(r["distance_km"], 2)}
