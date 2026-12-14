import json
import logging
import sys
import time
import uuid

from fastapi import FastAPI, Request

logger = logging.getLogger("spain_postal_api.access")

SKIP_PATHS = {"/health"}


def setup() -> None:
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(logging.Formatter("%(message)s"))
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)
    logger.propagate = False
    logging.getLogger("uvicorn.access").disabled = True


def register(app: FastAPI) -> None:
    setup()

    @app.middleware("http")
    async def log_requests(request: Request, call_next):
        request_id = request.headers.get("x-request-id") or uuid.uuid4().hex
        start = time.perf_counter()
        status = 500
        try:
            response = await call_next(request)
            status = response.status_code
            response.headers["X-Request-ID"] = request_id
            return response
        finally:
            if request.url.path not in SKIP_PATHS:
                logger.info(
                    json.dumps(
                        {
                            "request_id": request_id,
                            "method": request.method,
                            "path": request.url.path,
                            "query": request.url.query,
                            "status": status,
                            "duration_ms": round((time.perf_counter() - start) * 1000, 1),
                            "ip": request.client.host if request.client else None,
                        }
                    )
                )
