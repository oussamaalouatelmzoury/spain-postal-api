from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient

from app import caching

app = FastAPI()
caching.register(app)
state = {"value": 1}


@app.get("/v1/item")
def item():
    return {"value": state["value"]}


@app.get("/v1/missing")
def missing():
    raise HTTPException(404, "not here")


@app.post("/v1/item")
def create():
    return {"ok": True}


@app.get("/other")
def other():
    return {"ok": True}


client = TestClient(app)


def test_etag_is_stable_for_the_same_body():
    assert client.get("/v1/item").headers["etag"] == client.get("/v1/item").headers["etag"]


def test_etag_changes_when_the_body_changes():
    before = client.get("/v1/item").headers["etag"]
    state["value"] = 2
    after = client.get("/v1/item").headers["etag"]
    state["value"] = 1
    assert before != after


def test_matching_if_none_match_returns_empty_304():
    etag = client.get("/v1/item").headers["etag"]
    r = client.get("/v1/item", headers={"If-None-Match": etag})
    assert r.status_code == 304
    assert r.content == b""
    assert r.headers["cache-control"] == caching.CACHE_CONTROL


def test_body_is_unchanged_by_the_middleware():
    assert client.get("/v1/item").json() == {"value": 1}


def test_errors_are_not_cached():
    r = client.get("/v1/missing")
    assert r.status_code == 404
    assert "etag" not in r.headers


def test_post_is_not_cached():
    assert "etag" not in client.post("/v1/item").headers


def test_paths_outside_v1_are_not_cached():
    assert "etag" not in client.get("/other").headers
