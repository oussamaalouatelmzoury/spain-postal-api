from fastapi import FastAPI

app = FastAPI(
    title="Spain Postal API",
    description="Spanish postal codes, towns and provinces: lookup, "
    "accent-insensitive search and nearest-town geo queries.",
    version="2.0.0",
)


@app.get("/health", tags=["ops"])
async def health():
    return {"status": "ok"}