def test_404_has_uniform_format(client):
    r = client.get("/v1/postal-codes/99999")
    assert r.status_code == 404
    assert r.json() == {"error": {"code": "not_found", "message": "Postal code 99999 not found"}}


def test_unknown_route_has_uniform_format(client):
    r = client.get("/esto-no-existe")
    assert r.status_code == 404
    assert r.json()["error"]["code"] == "not_found"


def test_422_lists_the_invalid_field(client):
    r = client.get("/v1/postal-codes/4600")
    assert r.status_code == 422
    error = r.json()["error"]
    assert error["code"] == "validation_error"
    assert error["details"][0]["field"] == "postal_code"


def test_429_keeps_retry_after_header(client):
    from app.rate_limit import _hits

    _hits.clear()
    for _ in range(60):
        client.get("/v1/provinces")
    r = client.get("/v1/provinces")
    _hits.clear()
    assert r.status_code == 429
    assert r.json()["error"]["code"] == "rate_limited"
    assert r.headers["retry-after"] == "60"
