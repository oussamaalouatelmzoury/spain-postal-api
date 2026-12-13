import time
from collections import defaultdict

from fastapi import HTTPException, Request

LIMIT = 60  # requests
WINDOW = 60  # seconds

_hits: dict[str, list[float]] = defaultdict(list)


def rate_limit(request: Request) -> None:
    ip = request.client.host if request.client else "unknown"
    now = time.monotonic()
    hits = [t for t in _hits[ip] if now - t < WINDOW]
    if len(hits) >= LIMIT:
        raise HTTPException(429, "Too many requests", headers={"Retry-After": str(WINDOW)})
    hits.append(now)
    _hits[ip] = hits
