from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse

from app import caching, db, errors, request_log
from app.routers import v1


@asynccontextmanager
async def lifespan(app: FastAPI):
    await db.connect()
    await db.init_schema_and_data()
    yield
    await db.close()


DESCRIPTION = """
REST API for Spain's postal geography: **every postal code, town, province and street**.

- Accent-insensitive, typo-tolerant search
- Nearest-town and reverse geocoding with PostGIS
- Prefix autocomplete for search boxes
- GeoJSON output (`format=geojson`) for maps

**Pagination:** list endpoints accept `limit` and `offset`; province towns also return
the total in the `X-Total-Count` header.

**Caching:** responses carry an `ETag`; send it back in `If-None-Match` to get `304 Not Modified`.

**Rate limit:** 60 requests per minute per IP on `/v1`. Past that, `429` with `Retry-After`.
"""

TAGS = [
    {"name": "provinces", "description": "The 52 Spanish provinces and their towns."},
    {"name": "postal codes", "description": "Look up a postal code: its towns and streets."},
    {"name": "towns", "description": "Search, autocomplete and look up towns."},
    {"name": "streets", "description": "Search streets and localities from Correos data."},
    {"name": "geo", "description": "Coordinate-based queries."},
    {"name": "ops", "description": "Operational endpoints."},
]

app = FastAPI(
    title="Spain Postal API",
    description=DESCRIPTION,
    version="2.5.0",
    contact={"name": "Oussama Alouat", "url": "https://github.com/oussamaalouatelmzoury"},
    license_info={"name": "MIT", "url": "https://opensource.org/licenses/MIT"},
    openapi_tags=TAGS,
    lifespan=lifespan,
)

errors.register(app)
caching.register(app)
request_log.register(app)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET"],
    allow_headers=["*"],
    expose_headers=["X-Request-ID", "Retry-After", "ETag", "X-Total-Count"],
)

app.include_router(v1.router)


@app.get("/", include_in_schema=False)
async def root():
    return RedirectResponse("/docs")


@app.get("/health", tags=["ops"])
async def health():
    async with db.pool.acquire() as conn:
        await conn.fetchval("SELECT 1")
    return {"status": "ok"}
