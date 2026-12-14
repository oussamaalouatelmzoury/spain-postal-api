def test_response_has_etag_and_cache_control(client):
    r = client.get("/v1/provinces")
    assert r.headers["etag"].startswith('"')
    assert "max-age" in r.headers["cache-control"]


def test_matching_etag_returns_304(client):
    etag = client.get("/v1/provinces").headers["etag"]
    r = client.get("/v1/provinces", headers={"If-None-Match": etag})
    assert r.status_code == 304
    assert r.content == b""
    assert r.headers["etag"] == etag


def test_stale_etag_returns_200(client):
    r = client.get("/v1/provinces", headers={"If-None-Match": '"old"'})
    assert r.status_code == 200
    assert len(r.json()) == 52


def test_errors_are_not_cached(client):
    r = client.get("/v1/postal-codes/99999")
    assert r.status_code == 404
    assert "etag" not in r.headers


def test_health_is_not_cached(client):
    r = client.get("/health")
    assert "etag" not in r.headers
