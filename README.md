# Spain Postal API

[![CI](https://github.com/oussamaalouatelmzoury/spain-postal-api/actions/workflows/ci.yml/badge.svg)](https://github.com/oussamaalouatelmzoury/spain-postal-api/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.13-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-async-009688?logo=fastapi&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL_16-PostGIS_3.4-4169E1?logo=postgresql&logoColor=white)
[![codecov](https://codecov.io/gh/oussamaalouatelmzoury/spain-postal-api/branch/main/graph/badge.svg)](https://codecov.io/gh/oussamaalouatelmzoury/spain-postal-api)
![Docker](https://img.shields.io/badge/docker-compose-2496ED?logo=docker&logoColor=white)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)

A REST API for Spain's postal geography: every postal code, town, province and street, with typo-tolerant search, autocomplete, nearest-town, bounding box and reverse geocoding queries, and GeoJSON output for maps.

It is a ground-up rewrite of a 2019 Node.js + MySQL service, rebuilt on FastAPI, asyncpg and PostgreSQL + PostGIS.

**Interactive map:** <https://oussamaalouatelmzoury.github.io/spain-postal-api/> — search towns or postal codes, pan the map to load the towns in view, click anywhere for reverse geocoding.

**API docs:** <https://spain-postal-api.onrender.com/docs> — try every endpoint in the browser, no setup needed.
(Hosted on Render's free tier with a Neon Postgres database; the first request after a long idle period can take a few seconds.)

```bash
curl "localhost:8000/v1/towns/search?q=alcala%20enares"   # typo and missing accent
```

```json
[
  {
    "name": "Alcalá de Henares",
    "ine_code": "28005000000",
    "province": { "id": 28, "name": "Madrid" },
    "lat": 40.48033232,
    "lon": -3.36925102,
    "postal_codes": ["28801", "28802", "28803", "28804", "28805", "28806", "28807"]
  }
]
```

## Features

- **Postal code lookup**: which towns and streets a postal code covers.
- **Fuzzy town and street search**: ignores accents and case, tolerates typos, and ranks the best match first.
- **Autocomplete**: prefix suggestions as you type, with larger towns ranked first.
- **Nearest towns**: the closest towns to any coordinate, with distance in km and an optional search radius.
- **Reverse geocoding**: the town at any coordinate in Spain, within 20 km.
- **Bounding box search**: the towns inside a map's visible area, larger towns first, with the total in `X-Total-Count`.
- **GeoJSON output**: add `format=geojson` to town list endpoints to get a `FeatureCollection` ready for Leaflet, Mapbox or QGIS.
- **Pagination**: `limit`/`offset` on list endpoints, with the total in an `X-Total-Count` header.
- **Complete dataset**: 52 provinces, 8,124 towns, 14,665 postal code ↔ town links and 156,510 streets and localities.
- **Zero-setup data**: the database schema is created and the data loaded automatically on first start.
- **Uniform error format**: every error returns the same JSON shape with a stable `code`.
- **HTTP caching**: `ETag` and `Cache-Control` on every `/v1` response; clients that send `If-None-Match` get `304 Not Modified` with no body.
- **Rate limited**: 60 requests per minute per IP on `/v1` (returns `429` with `Retry-After`), using the real client IP behind the proxy.
- **CORS enabled**: callable from any web page (read-only, `GET` only), as the demo map does.
- **Observable**: structured JSON request logs and an `X-Request-ID` header on every response.
- **Documented**: OpenAPI docs with summaries, parameter descriptions, examples and error responses.
- **Tested in CI**: 82 unit and integration tests (integration against a real PostGIS database), coverage tracked on Codecov, enforced minimum of 85%.

## Quick start

With Docker, the whole stack (API + PostGIS) starts with one command:

```bash
git clone https://github.com/oussamaalouatelmzoury/spain-postal-api.git
cd spain-postal-api
docker compose up --build
```

Then open the interactive API docs at **<http://localhost:8000/docs>**.

<details>
<summary>Run the API locally without Docker</summary>

Requires Python 3.13. The database still runs in Docker.

```bash
docker compose up -d db

python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

fastapi dev app/main.py
```

Run it from the repository root: the CSV files are read from `data/`.
The connection string is read from `DATABASE_URL` (default `postgresql://postal:postal@localhost:5433/postal`).

</details>

## API

| Method | Endpoint                                             | Description                                         | GeoJSON |
| ------ | ---------------------------------------------------- | --------------------------------------------------- | :-----: |
| GET    | `/v1/provinces`                                      | All provinces                                       |         |
| GET    | `/v1/provinces/{province_id}/towns`                  | Towns in a province (paginated)                     |    ✓    |
| GET    | `/v1/postal-codes/{postal_code}`                     | Towns covered by a postal code                      |         |
| GET    | `/v1/postal-codes/{postal_code}/streets`             | Streets and localities in a postal code (paginated) |         |
| GET    | `/v1/autocomplete?q=`                                | Fast town name suggestions as you type              |         |
| GET    | `/v1/towns/search?q=`                                | Fuzzy search towns by name (paginated)              |    ✓    |
| GET    | `/v1/towns/nearest?lat=&lon=`                        | Closest towns to a coordinate                       |    ✓    |
| GET    | `/v1/towns/bbox?min_lat=&min_lon=&max_lat=&max_lon=` | Towns inside a bounding box, larger first           |    ✓    |
| GET    | `/v1/reverse?lat=&lon=`                              | Town at a coordinate (reverse geocoding)            |         |
| GET    | `/v1/towns/{ine_code}`                               | A town by its official INE code                     |         |
| GET    | `/v1/streets/search?q=`                              | Fuzzy search streets, optionally within a city      |         |
| GET    | `/health`                                            | Liveness check, including the database connection   |         |

All inputs are validated: a malformed postal code or out-of-range coordinate returns `422`, and an unknown postal code or INE code returns `404`. Full parameter documentation is generated by OpenAPI at `/docs`.

### Pagination

List endpoints accept `limit` and `offset`. `/v1/provinces/{province_id}/towns` and `/v1/towns/bbox` also return the total number of results in the `X-Total-Count` header, so clients can build page controls or know when a result was truncated:

```bash
curl -si "localhost:8000/v1/provinces/9/towns?limit=3&offset=0" | grep -i x-total-count
# x-total-count: 371
```

Results have a stable order (ties broken by a unique key), so pages never overlap or skip a town.

### Errors

Every error has the same shape:

```json
{ "error": { "code": "not_found", "message": "Postal code 99999 not found" } }
```

Validation errors also list the invalid fields:

```json
{
  "error": {
    "code": "validation_error",
    "message": "Invalid request parameters",
    "details": [{ "field": "lat", "message": "Input should be less than or equal to 44" }]
  }
}
```

| Status | `code`               |
| ------ | -------------------- |
| 400    | `bad_request`        |
| 404    | `not_found`          |
| 405    | `method_not_allowed` |
| 422    | `validation_error`   |
| 429    | `rate_limited`       |
| 500    | `internal_error`     |

### Caching

Every successful `/v1` response carries an `ETag` and `Cache-Control: public, max-age=86400`:

```bash
curl -si "localhost:8000/v1/provinces" | grep -iE "etag|cache-control"
# etag: "408e26c2422b0dd86a7078ab36381b59"
# cache-control: public, max-age=86400

curl -si -H 'If-None-Match: "408e26c2422b0dd86a7078ab36381b59"' "localhost:8000/v1/provinces" | head -1
# HTTP/1.1 304 Not Modified
```

### Examples

**Nearest towns within 10 km of a point:**

```bash
curl "localhost:8000/v1/towns/nearest?lat=40.4818&lon=-3.3644&limit=3&radius_km=10"
```

| Town                  | Province | `distance_km` |
| --------------------- | -------- | ------------- |
| Alcalá de Henares     | Madrid   | 0.44          |
| Camarma de Esteruelas | Madrid   | 7.68          |
| Villalbilla           | Madrid   | 7.85          |

**Towns visible on a map (bounding box):**

```bash
curl "localhost:8000/v1/towns/bbox?min_lat=40.3&min_lon=-3.9&max_lat=40.6&max_lon=-3.5&limit=3&format=geojson"
```

Returns the three largest towns in the area, Madrid first, as a GeoJSON `FeatureCollection`, and the total number of towns in the box in `X-Total-Count`.

**GeoJSON for maps:**

```bash
curl "localhost:8000/v1/towns/nearest?lat=39.4699&lon=-0.3763&limit=3&format=geojson"
```

```json
{
  "type": "FeatureCollection",
  "features": [
    {
      "type": "Feature",
      "geometry": { "type": "Point", "coordinates": [-0.37565717, 39.47534441] },
      "properties": {
        "name": "València",
        "ine_code": "46250000000",
        "province": { "id": 46, "name": "Valencia/València" },
        "postal_codes": ["46001", "46002", "..."],
        "distance_km": 0.61
      }
    },
    { "type": "Feature", "geometry": { "...": "..." }, "properties": { "name": "Mislata", "distance_km": 3.59 } },
    { "type": "Feature", "geometry": { "...": "..." }, "properties": { "name": "Alboraia/Alboraya", "distance_km": 4.06 } }
  ]
}
```

The response has the `application/geo+json` content type and can be passed straight to `L.geoJSON(...)` in Leaflet or pasted into [geojson.io](https://geojson.io).

**Reverse geocoding:**

```bash
curl "localhost:8000/v1/reverse?lat=39.4699&lon=-0.3763"
```

Returns València, 0.61 km away. A point in the sea returns `404`, and a point outside Spain returns `422`.

**Autocomplete as you type:**

```bash
curl "localhost:8000/v1/autocomplete?q=val&limit=3"
```

```json
[
  { "ine_code": "46250000000", "name": "València", "province": "Valencia/València" },
  { "ine_code": "47186000000", "name": "Valladolid", "province": "Valladolid" },
  { "ine_code": "33034000000", "name": "Valdés", "province": "Asturias" }
]
```

**Street search within a city:**

```bash
curl "localhost:8000/v1/streets/search?q=gran%20via&city=madrid&limit=2"
```

```json
[
  { "postal_code": "28013", "name": "GRAN VIA", "street_type": null, "kind": "street", "city": "Madrid" },
  { "postal_code": "28032", "name": "GRAN VIA DEL ESTE", "street_type": "Avenida", "kind": "street", "city": "Madrid" }
]
```

## Demo map

[`docs/index.html`](docs/index.html) is a single static page, served by GitHub Pages, that uses the live API from the browser (CORS):

- **Pan and zoom**: calls `/v1/towns/bbox?format=geojson` with the visible area and draws the result with Leaflet. Fewer, larger towns when zoomed out; more when zoomed in.
- **One search box**: letters call `/v1/autocomplete`; five digits call `/v1/postal-codes/{postal_code}`.
- **Click anywhere**: `/v1/reverse` finds the town at that point.

Requests are debounced to stay inside the rate limit, and a request counter discards stale responses when the map moves faster than the API answers.

## Technical highlights

**Layered design.**
Routers only handle HTTP: parameter validation, response models and output format (JSON or GeoJSON). The logic lives in plain async functions in `app/services/`, which take a connection, run the SQL and raise domain errors such as `NotFoundError`; an exception handler maps those to the uniform `404` response. Services know nothing about HTTP, so they are unit tested with a fake connection and no database.

**Accent-insensitive, typo-tolerant search that stays fast.**
Names are normalised with an `IMMUTABLE` SQL function, `norm()` (`lower(unaccent(...))`). Because it is immutable, PostgreSQL can index it: a GIN trigram index (`pg_trgm`) on `norm(name)` serves both fuzzy matches (`%`) and substring matches (`LIKE`). Results are ranked by exact match, then prefix match, then trigram similarity.

**Autocomplete ranked by town size.**
A B-tree index with `text_pattern_ops` on `norm(name)` serves prefix matches (`LIKE 'val%'`). With no population data in the dataset, suggestions are ranked by the number of postal codes per town as a proxy for size, so typing `val` suggests València and Valladolid before small villages.

**Nearest-neighbour and reverse geocoding with PostGIS.**
Each town has a `geography(Point, 4326)` column, *generated* from its latitude and longitude so it can never drift out of sync. A GiST index supports KNN ordering (`<->`), so the closest towns are found without scanning the table. The optional radius uses `ST_DWithin`, and distances are true distances on the globe in km. Reverse geocoding reuses the same query with a single result and a 20 km radius.

**Bounding box search for maps.**
`/v1/towns/bbox` filters on the latitude and longitude columns (B-tree index) rather than on a `geography` envelope: with `geography`, the box edges are great-circle arcs, so towns near the southern edge would be missed. Results are ranked by size (number of postal codes), so when `limit` truncates a large box the main towns are still shown, and `X-Total-Count` tells the client how many there are in total.

**GeoJSON without a second code path.**
The same query feeds both formats. With `format=geojson`, the endpoint wraps the results in a `FeatureCollection` (coordinates in GeoJSON's `[lon, lat]` order, every other field in `properties`) and returns it as `application/geo+json`. The default JSON response is still validated by its Pydantic model.

**Stable pagination.**
Paginated queries use `LIMIT`/`OFFSET` with a total ordering: every `ORDER BY` ends with a unique key, so two towns with the same name never swap places between pages. The total count comes from a separate, cheap count query and is returned in `X-Total-Count`, keeping the response body a plain list for backwards compatibility.

**Fully async request path.**
Endpoints use an `asyncpg` connection pool injected through FastAPI dependencies. Queries are plain, parameterised SQL in a single module, so it is clear what each endpoint runs, with no ORM in between. Responses are typed with Pydantic models, which also drive the OpenAPI docs.

**Uniform errors.**
Exception handlers turn every `HTTPException`, validation error and domain error into the same `{"error": {...}}` envelope, keeping headers such as `Retry-After`. Clients can switch on a stable `code` instead of parsing messages.

**HTTP caching with ETags.**
The dataset rarely changes, so a middleware hashes each successful `/v1` response into an `ETag` and adds `Cache-Control: public, max-age=86400`. A client that sends the ETag back in `If-None-Match` gets an empty `304 Not Modified`, which saves bandwidth and lets browsers and CDNs cache responses. Errors and `/health` are never cached.

**Rate limiting without extra infrastructure.**
A FastAPI dependency on the `/v1` router keeps a sliding window of request timestamps per client IP and returns `429` past 60 requests per minute. `FORWARDED_ALLOW_IPS` lets uvicorn read the real client IP from the proxy's `X-Forwarded-For` header. It is in-memory, which fits a single instance; several replicas would need a shared store such as Redis.

**Structured request logs.**
A middleware writes one JSON line per request (method, path, status, duration, client IP) and returns an `X-Request-ID` header. An incoming `X-Request-ID` is reused, so a request can be traced across services.

**Self-initialising database.**
On startup the API applies an idempotent schema (`CREATE ... IF NOT EXISTS`) and, if the tables are empty, bulk-loads the CSV data with PostgreSQL `COPY`, all inside one transaction. A Postgres advisory lock (`pg_advisory_xact_lock`) makes sure only one process initialises at a time, so several instances can start together safely. A fresh environment needs no migration or seed step.

**Data integrity in the schema.**
Composite primary and foreign keys model the many-to-many relation between postal codes and towns. `CHECK` constraints enforce the formats of postal codes (5 digits) and INE codes (11 digits).

## Performance

Every query pattern is backed by an index. [`scripts/benchmark.sql`](scripts/benchmark.sql) runs each one with `EXPLAIN ANALYZE`, first normally and then with index scans disabled for the session (nothing is dropped), so the plans and timings can be compared:

| Query | Index | With index | Without (seq scan) | Speed-up |
| --- | --- | ---: | ---: | ---: |
| Fuzzy street search, 156k rows | GIN `pg_trgm` | 5.3 ms | 61.1 ms | ~12× |
| Streets by postal code | B-tree | 0.38 ms | 9.4 ms | ~25× |
| Nearest 5 towns (KNN) | GiST `geography` | 0.09 ms | 4.7 ms | ~53× |
| Autocomplete prefix | B-tree `text_pattern_ops` | 0.45 ms | 8.9 ms | ~20× |

```bash
docker compose exec -T db psql -U postal -d postal < scripts/benchmark.sql
```

Measured locally on PostgreSQL 16 + PostGIS 3.4 in Docker (amd64 image emulated on Apple Silicon), taking the third of three runs so caches are warm. Absolute times depend on the machine; the ratios are the point. The script warms up PostGIS first: the first call to a PostGIS function in a session loads the extension library, which otherwise shows up as ~60 ms on the first spatial query.

The KNN index matters most as the table grows: without it, every query computes the distance to all 8,124 towns and sorts them; with it, the GiST index returns the nearest ones directly.

## Data pipeline

The data is versioned in [`data/`](data/) as clean CSV files, produced by two one-off scripts:

- [`scripts/mysql_dump_to_csv.py`](scripts/mysql_dump_to_csv.py) migrates the provinces, towns and postal codes from the legacy MySQL dumps. Along the way it fixed two problems in the original data: **latitude and longitude were swapped** in the source, and postal and INE codes had **lost their leading zeros** (`1001` → `01001000000`).
- [`scripts/correos_to_csv.py`](scripts/correos_to_csv.py) parses 152 raw street files from Correos (Spain's postal service) into `streets.csv`. It restores articles moved to the end of names (`Hospitalet de Llobregat,l'` → `l'Hospitalet de Llobregat`) and separates street types from street names.

## Testing and CI

```bash
pip install -r requirements-dev.txt
pre-commit install          # Ruff and file checks before every commit
pytest tests/unit           # unit tests, no database needed
docker compose up -d db
pytest --cov                # 82 tests (unit + integration) + coverage report
ruff check . && ruff format --check .
```

Unit tests cover the services, the GeoJSON conversion and the caching middleware in isolation, with no database. Integration tests call the real endpoints against a real PostGIS database rather than mocks. Coverage is reported to [Codecov](https://codecov.io/gh/oussamaalouatelmzoury/spain-postal-api) on every push, and CI fails if it drops below 85%.

GitHub Actions runs the linter, the formatting check and the full test suite with coverage against a PostGIS service container on every push and pull request. [pre-commit](https://pre-commit.com) runs Ruff and basic file checks locally before every commit, so formatting issues never reach CI. Dependabot keeps pip packages, GitHub Actions and the Docker base image up to date.

## What changed from v1 (2019)

| v1 — Node.js + Express + MySQL | v2 — FastAPI + asyncpg + PostGIS |
| --- | --- |
| SQL built by string interpolation: **SQL injection** (`x' OR '1'='1` returned every town) | Parameterised queries only, with a test proving the attack is harmless |
| SQL, HTTP and formatting mixed in each route handler | Routers, services and SQL in separate layers |
| Coordinates lookup by **exact equality**: almost never matched | Nearest-town, bounding box and reverse geocoding queries |
| Accent- and case-sensitive `LIKE '%name%'` | Indexed trigram search, accent- and case-insensitive, typo-tolerant |
| Whole result sets returned at once | Stable `limit`/`offset` pagination with `X-Total-Count` |
| JSON only | JSON or GeoJSON, and a live demo map |
| No caching | `ETag` + `Cache-Control`, `304 Not Modified` |
| A new MySQL connection opened and closed on **every request** | Async connection pool |
| Manual setup with MySQL Workbench and SQL dumps | `docker compose up`: schema and data load automatically |
| Latitude and longitude **swapped** in the data | Fixed during migration and covered by a test |
| No street data | 156,510 streets and localities from Correos |
| Inconsistent errors, no limits, no logs | Uniform error format, rate limiting, structured logs |
| No tests | 82 unit and integration tests in CI, coverage tracked on Codecov |
| DB password and certificates committed to the repo | Configuration from environment variables only |

## Deployment

Everything runs on free tiers, no credit card required:

- **API:** [Render](https://render.com) web service built from the `Dockerfile`, auto-deployed on every push.
- **Database:** [Neon](https://neon.tech) serverless PostgreSQL (Frankfurt) with PostGIS, `pg_trgm` and `unaccent`.
- **Demo map:** GitHub Pages, served from `docs/` on `main`.
- The data is loaded once from a local machine; on later starts the API finds the tables populated and skips the load.
- The asyncpg pool closes idle connections after 60 s so it never reuses a connection Neon has already dropped while suspended.

## Project structure

```text
app/
├── main.py          # App, OpenAPI metadata, middleware, lifespan, /health
├── routers/v1.py    # Versioned /v1 endpoints (HTTP only)
├── services/        # Business logic: provinces, towns, postal codes, streets
├── exceptions.py    # Domain errors (NotFoundError)
├── queries.py       # All SQL, parameterised
├── schemas.py       # Pydantic response models
├── schema.sql       # Tables, constraints, indexes, extensions
├── db.py            # asyncpg pool, locked schema init and CSV bulk loading
├── caching.py       # ETag + Cache-Control, 304 Not Modified
├── geojson.py       # GeoJSON FeatureCollection responses
├── errors.py        # Uniform JSON error format
├── rate_limit.py    # Per-IP sliding-window rate limiter
├── request_log.py   # JSON request logs and X-Request-ID
└── config.py        # Settings from environment
docs/                # Interactive Leaflet demo (GitHub Pages)
data/                # Clean CSV datasets (+ raw Correos files)
scripts/             # One-off data migration scripts + query benchmark (benchmark.sql)
tests/               # pytest: unit/ (no database) + integration suite
Dockerfile, docker-compose.yml, .pre-commit-config.yaml, .github/ (CI + Dependabot)
```

## Tech stack

- **API:** Python 3.13, FastAPI, Pydantic, asyncpg
- **Database:** PostgreSQL 16, PostGIS 3.4, `pg_trgm`, `unaccent`
- **Demo:** Leaflet, OpenStreetMap tiles, GitHub Pages
- **Tooling:** Docker Compose, pytest, pytest-cov, Ruff, pre-commit, GitHub Actions, Codecov, Dependabot

## License

The source code is released under the [MIT License](LICENSE).

The MIT License covers the code only. The datasets in [`data/`](data/) come from third parties (including street files from Correos) and remain subject to their original terms of use.
