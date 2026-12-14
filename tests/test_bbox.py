VALENCIA = {"min_lat": 39.40, "min_lon": -0.45, "max_lat": 39.55, "max_lon": -0.30}
MADRID = {"min_lat": 40.30, "min_lon": -3.90, "max_lat": 40.60, "max_lon": -3.50}
SEA = {"min_lat": 39.00, "min_lon": 1.80, "max_lat": 39.20, "max_lon": 2.20}


def test_bbox_returns_towns_inside_the_box(client):
    r = client.get("/v1/towns/bbox", params=VALENCIA)
    assert r.status_code == 200
    towns = r.json()
    assert "València" in {t["name"] for t in towns}
    for t in towns:
        assert VALENCIA["min_lat"] <= t["lat"] <= VALENCIA["max_lat"]
        assert VALENCIA["min_lon"] <= t["lon"] <= VALENCIA["max_lon"]


def test_bbox_puts_larger_towns_first(client):
    r = client.get("/v1/towns/bbox", params={**MADRID, "limit": 1})
    assert r.json()[0]["name"] == "Madrid"


def test_bbox_total_count_and_limit(client):
    r = client.get("/v1/towns/bbox", params={**MADRID, "limit": 5})
    assert len(r.json()) == 5
    assert int(r.headers["x-total-count"]) > 5


def test_bbox_in_the_sea_is_empty(client):
    r = client.get("/v1/towns/bbox", params=SEA)
    assert r.json() == []
    assert r.headers["x-total-count"] == "0"


def test_inverted_bbox_returns_422(client):
    params = {**VALENCIA, "min_lat": 39.55, "max_lat": 39.40}
    r = client.get("/v1/towns/bbox", params=params)
    assert r.status_code == 422
    assert r.json()["error"]["code"] == "validation_error"


def test_bbox_as_geojson(client):
    r = client.get("/v1/towns/bbox", params={**VALENCIA, "format": "geojson"})
    assert r.headers["content-type"] == "application/geo+json"
    assert r.json()["features"]
