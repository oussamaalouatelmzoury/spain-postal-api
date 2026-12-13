from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.responses import RedirectResponse

from app import db
from app.routers import v1


@asynccontextmanager
async def lifespan(app: FastAPI):
    await db.connect()
    await db.init_schema_and_data()
    yield
    await db.close()


app = FastAPI(
    title="Spain Postal API",
    description="Spanish postal codes, towns and provinces: lookup, "
    "accent-insensitive search and nearest-town geo queries.",
    version="2.1.0",
    lifespan=lifespan,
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
