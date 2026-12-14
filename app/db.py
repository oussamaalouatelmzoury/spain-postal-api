from pathlib import Path

import asyncpg

from app.config import settings

pool: asyncpg.Pool | None = None

# Any constant works: every process that starts the API takes the same lock.
INIT_LOCK_ID = 4242


async def connect() -> None:
    global pool
    pool = await asyncpg.create_pool(
        settings.database_url,
        min_size=1,
        max_size=5,
        # Close idle connections before serverless Postgres (Neon) suspends and drops them
        max_inactive_connection_lifetime=60,
    )


async def init_schema_and_data() -> None:
    schema = (Path(__file__).parent / "schema.sql").read_text()
    async with pool.acquire() as conn, conn.transaction():
        await conn.execute("SELECT pg_advisory_xact_lock($1)", INIT_LOCK_ID)
        await conn.execute(schema)

        if not await conn.fetchval("SELECT count(*) FROM provinces"):
            await load_csv(conn, "provinces", "data/provinces.csv", ["province_id", "name"])
            await load_csv(
                conn,
                "towns",
                "data/towns.csv",
                ["province_id", "town_id", "name", "ine_code", "lat", "lon"],
            )
            await load_csv(
                conn,
                "postal_codes",
                "data/postal_codes.csv",
                ["postal_code", "province_id", "town_id"],
            )
            await conn.execute("UPDATE towns SET lat = NULL, lon = NULL WHERE lat = 0 AND lon = 0")

        if not await conn.fetchval("SELECT count(*) FROM streets"):
            await load_csv(
                conn,
                "streets",
                "data/streets.csv",
                ["postal_code", "name", "street_type", "kind", "city"],
            )


async def load_csv(conn, table: str, path: str, columns: list[str]) -> None:
    await conn.copy_to_table(table, source=path, columns=columns, format="csv", header=True)


async def close() -> None:
    await pool.close()
