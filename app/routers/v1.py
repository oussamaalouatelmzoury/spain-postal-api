from typing import Annotated, Literal

import asyncpg
from fastapi import APIRouter, Depends, HTTPException, Path, Query, Response

from app import db
from app.geojson import GEOJSON_RESPONSE, geojson_response
from app.rate_limit import rate_limit
from app.schemas import NearbyTown, PostalCode, Province, Street, Suggestion, Town
from app.services import postal_codes, provinces, streets, towns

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
OffsetParam = Annotated[int, Query(ge=0, description="Number of results to skip.")]

TOTAL_COUNT_HEADER = {
    "X-Total-Count": {"description": "Total number of results", "schema": {"type": "integer"}}
}


async def get_conn():
    async with db.pool.acquire() as conn:
        yield conn


Conn = Annotated[asyncpg.Connection, Depends(get_conn)]


def respond(
    items: list[dict], fmt: str, response: Response | None = None, total: int | None = None
):
    """Return items as JSON or GeoJSON, adding X-Total-Count when a total is given."""
    if fmt == "geojson":
        result = geojson_response(items)
        if total is not None:
            result.headers["X-Total-Count"] = str(total)
        return result
    if response is not None and total is not None:
        response.headers["X-Total-Count"] = str(total)
    return items


# --- Provinces ---------------------------------------------------------------


@router.get(
    "/provinces", response_model=list[Province], tags=["provinces"], summary="List provinces"
)
async def list_provinces(conn: Conn):
    """Return the 52 Spanish provinces, sorted by name."""
    return await provinces.list_all(conn)


@router.get(
    "/provinces/{province_id}/towns",
    response_model=list[Town],
    tags=["provinces"],
    summary="Towns in a province",
    responses={200: {**GEOJSON_RESPONSE[200], "headers": TOTAL_COUNT_HEADER}},
)
async def towns_in_province(
    response: Response,
    conn: Conn,
    province_id: ProvinceIdParam,
    limit: Annotated[int, Query(ge=1, le=500, description="Page size.")] = 100,
    offset: OffsetParam = 0,
    fmt: FormatParam = "json",
):
    """Return the towns in a province, sorted by name, with their postal codes.

    Paginated with `limit` and `offset`; the total is in the `X-Total-Count` header.
    """
    items, total = await towns.in_province(conn, province_id, limit, offset)
    return respond(items, fmt, response, total)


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
    return await postal_codes.get(conn, postal_code)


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
    offset: OffsetParam = 0,
):
    """Return the streets and localities in a postal code, sorted by name and paginated."""
    return await postal_codes.streets(conn, postal_code, kind, limit, offset)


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
    return await towns.autocomplete(conn, q, limit)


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
    offset: OffsetParam = 0,
    fmt: FormatParam = "json",
):
    """Fuzzy search: exact matches first, then names starting with `q`, then the most similar.

    Paginated with `limit` and `offset`.
    """
    return respond(await towns.search(conn, q, province_id, limit, offset), fmt)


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
    return respond(await towns.nearest(conn, lat, lon, limit, radius_km), fmt)


@router.get(
    "/towns/bbox",
    response_model=list[Town],
    tags=["geo"],
    summary="Towns inside a bounding box",
    responses={200: {**GEOJSON_RESPONSE[200], "headers": TOTAL_COUNT_HEADER}},
)
async def towns_in_bbox(
    response: Response,
    conn: Conn,
    min_lat: LatParam,
    min_lon: LonParam,
    max_lat: LatParam,
    max_lon: LonParam,
    limit: Annotated[int, Query(ge=1, le=500, description="Maximum results.")] = 200,
    fmt: FormatParam = "json",
):
    """Return the towns inside a rectangle, larger towns first.

    Meant for maps: pass the visible area and draw the result. The total number of towns
    in the box is in the `X-Total-Count` header, so the client knows when `limit` cut it.
    """
    if min_lat >= max_lat or min_lon >= max_lon:
        raise HTTPException(422, "min_lat and min_lon must be lower than max_lat and max_lon")
    items, total = await towns.in_bbox(conn, min_lat, min_lon, max_lat, max_lon, limit)
    return respond(items, fmt, response, total)


@router.get(
    "/towns/{ine_code}",
    response_model=Town,
    tags=["towns"],
    summary="Town by INE code",
    responses={404: {"description": "Town not found"}},
)
async def get_town(conn: Conn, ine_code: IneCodeParam):
    """Return a town by its official INE (Spanish statistics office) code."""
    return await towns.by_ine_code(conn, ine_code)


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
    return await streets.search(conn, q, city, limit)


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
    return await towns.reverse(conn, lat, lon)
