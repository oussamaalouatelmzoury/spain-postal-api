from contextlib import asynccontextmanager

from fastapi import FastAPI

from app import db


@asynccontextmanager
async def lifespan(app: FastAPI):
    db.connect()
    db.init_schema_and_data()
    yield
    db.close()

app = FastAPI(
    title="Spain Postal API",
    description="Spanish postal codes, towns and provinces: lookup, "
    "accent-insensitive search and nearest-town geo queries.",
    version="2.0.0",
    lifespan=lifespan,
)


@app.get("/health", tags=["ops"])
async def health():
    async with db.pool.acquire() as conn:
        await conn.fetchval("SELECT 1")
    return {"status": "ok"}