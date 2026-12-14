import hashlib

from fastapi import FastAPI, Request, Response

CACHE_CONTROL = "public, max-age=86400"


def register(app: FastAPI) -> None:
    @app.middleware("http")
    async def etag_middleware(request: Request, call_next):
        response = await call_next(request)

        cacheable = (
            request.method == "GET"
            and request.url.path.startswith("/v1")
            and response.status_code == 200
        )
        if not cacheable:
            return response

        body = b"".join([chunk async for chunk in response.body_iterator])
        etag = '"' + hashlib.blake2b(body, digest_size=16).hexdigest() + '"'

        if request.headers.get("if-none-match") == etag:
            return Response(status_code=304, headers={"ETag": etag, "Cache-Control": CACHE_CONTROL})

        headers = dict(response.headers)
        headers["ETag"] = etag
        headers["Cache-Control"] = CACHE_CONTROL
        return Response(content=body, status_code=200, headers=headers)
