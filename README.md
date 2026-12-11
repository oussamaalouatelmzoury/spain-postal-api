# Spain Postal API

A REST API for looking up Spanish postal codes, towns and provinces, with a town-name search that ignores accents and tolerates typos.

Built with FastAPI, asyncpg and PostgreSQL + PostGIS. It replaces an earlier Node.js + MySQL version from 2019.

## Data

| Table          | Rows   | Contents                                                  |
| -------------- | ------ | --------------------------------------------------------- |
| `provinces`    | 52     | Provinces, including Ceuta and Melilla (ids 1–52)         |
| `towns`        | 8,124  | Towns with an 11-digit INE code and coordinates           |
| `postal_codes` | 14,665 | Postal code ↔ town links (many-to-many)                   |

The data is versioned in [data/](data/) as CSV files and loaded automatically the first time the API starts (see [How the data is loaded](#how-the-data-is-loaded)).

## Getting started

Requirements: Python 3.11+ and Docker.

```bash
# 1. Database (PostGIS on port 5433)
docker compose up -d

# 2. Python environment
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# 3. API
uvicorn app.main:app --reload
```

The API runs at <http://localhost:8000>. Interactive docs (Swagger) are at <http://localhost:8000/docs>.

> Run `uvicorn` from the repository root: the CSV files are read with relative paths (`data/*.csv`).

### Configuration

| Variable       | Default                                            |
| -------------- | -------------------------------------------------- |
| `DATABASE_URL` | `postgresql://postal:postal@localhost:5433/postal` |

Set it as an environment variable (it is read by `pydantic-settings`, see [app/config.py](app/config.py)).

## Endpoints

| Method | Path                                | Description                                       |
| ------ | ----------------------------------- | ------------------------------------------------- |
| GET    | `/health`                           | Checks that the API can reach the database        |
| GET    | `/v1/provinces`                     | All provinces, sorted by name                     |
| GET    | `/v1/provinces/{province_id}/towns` | Towns in a province (`province_id` from 1 to 52)  |
| GET    | `/v1/postal-codes/{postal_code}`    | Towns covered by a postal code                    |
| GET    | `/v1/towns/{ine_code}`              | A town by its INE code (11 digits)                |
| GET    | `/v1/towns/search`                  | Search towns by name                              |

Every town is returned in the same shape:

```json
{
  "name": "Alcalá de Henares",
  "ine_code": "28005000000",
  "province": { "id": 28, "name": "Madrid" },
  "lat": 40.48033232,
  "lon": -3.36925102,
  "postal_codes": ["28801", "28802", "28803", "28804", "28805", "28806", "28807"]
}
```

`lat` and `lon` can be `null` when a town has no coordinates.

### Postal code lookup

```bash
curl localhost:8000/v1/postal-codes/28801
```

```json
{
  "postal_code": "28801",
  "province": { "id": 28, "name": "Madrid" },
  "towns": [ { "name": "Alcalá de Henares", "ine_code": "28005000000", "...": "..." } ]
}
```

A single postal code can cover several towns, which is why `towns` is a list. An unknown code returns `404`; a code that is not 5 digits returns `422`.

### Town search

```bash
curl "localhost:8000/v1/towns/search?q=alcala%20henares&province_id=28&limit=5"
```

| Parameter     | Required | Description                               |
| ------------- | -------- | ----------------------------------------- |
| `q`           | yes      | Search text (2–100 characters)            |
| `province_id` | no       | Limit results to one province (1–52)      |
| `limit`       | no       | Maximum results (1–50, default 10)        |

The search:

- **Ignores accents and case**: `alcala` matches "Alcalá".
- **Tolerates typos** using trigram similarity (`pg_trgm`).
- **Matches substrings**: `henares` matches "Alcalá de Henares".

Results are ranked by exact match first, then names that start with the query, then similarity, and finally alphabetically.

## Project structure

```
app/
  main.py           # FastAPI app, lifespan and /health
  config.py         # Settings (DATABASE_URL)
  db.py             # asyncpg pool, schema setup and CSV loading
  schema.sql        # PostgreSQL tables, indexes and extensions
  queries.py        # SQL queries
  schemas.py        # Response models (Pydantic)
  routers/v1.py     # /v1 endpoints
data/               # CSV files with provinces, towns and postal codes
scripts/
  mysql_dump_to_csv.py  # One-off conversion from the 2019 MySQL dumps
docker-compose.yml  # PostgreSQL 16 + PostGIS 3.4
```

## How the data is loaded

On startup the API:

1. Runs [app/schema.sql](app/schema.sql). It is idempotent (`IF NOT EXISTS`), so it is safe to run on every start.
2. If the `provinces` table is empty, loads the three CSV files with `COPY` inside a single transaction.
3. Sets `(0, 0)` coordinates to `NULL`, since in the source data they mean "no coordinates".

To reload the data from scratch, remove the database volume:

```bash
docker compose down -v
docker compose up -d
```

### Schema

- `towns.geog` is a `geography(Point, 4326)` column generated from `lat`/`lon`, ready for geographic queries.
- Search uses the `norm(text)` function (`lower(unaccent(...))`), marked `IMMUTABLE` so it can be indexed, and a GIN trigram index on `norm(name)`.

### Where the CSV files come from

The CSV files were generated once from the 2019 MySQL dumps with [scripts/mysql_dump_to_csv.py](scripts/mysql_dump_to_csv.py):

```bash
python scripts/mysql_dump_to_csv.py <dump_dir> data
```

The migration fixed these problems in the original data:

- The `lat` and `lon` columns were swapped.
- INE codes and postal codes had lost their leading zeros (`1001` → `01001000000`).
