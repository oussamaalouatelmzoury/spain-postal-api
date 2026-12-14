def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


def test_unknown_url_returns_404(client):
    r = client.get("/esto-no-existe")
    assert r.status_code == 404


def test_root_redirects_to_docs(client):
    r = client.get("/", follow_redirects=False)
    assert r.status_code == 307
    assert r.headers["location"] == "/docs"


def test_cors_allows_any_origin(client):
    r = client.get("/v1/provinces", headers={"Origin": "https://example.com"})
    assert r.headers["access-control-allow-origin"] == "*"


def test_cors_preflight(client):
    r = client.options(
        "/v1/towns/search",
        headers={"Origin": "https://example.com", "Access-Control-Request-Method": "GET"},
    )
    assert r.status_code == 200
    assert "GET" in r.headers["access-control-allow-methods"]
