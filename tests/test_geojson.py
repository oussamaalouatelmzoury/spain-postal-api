def test_nearest_as_geojson(client):
    r = client.get(
        "/v1/towns/nearest", params={"lat": 39.4699, "lon": -0.3763, "format": "geojson"}
    )
    assert r.status_code == 200
    assert r.headers["content-type"] == "application/geo+json"
    body = r.json()
    assert body["type"] == "FeatureCollection"
    first = body["features"][0]
    assert first["properties"]["name"] == "València"
    lon, lat = first["geometry"]["coordinates"]
    assert -1 < lon < 0 and 39 < lat < 40  # lon first


def test_province_towns_as_geojson(client):
    r = client.get("/v1/provinces/12/towns", params={"format": "geojson"})
    features = r.json()["features"]
    assert features
    assert all(f["type"] == "Feature" for f in features)


def test_search_as_geojson(client):
    r = client.get("/v1/towns/search", params={"q": "valencia", "format": "geojson"})
    assert r.json()["features"][0]["properties"]["name"] == "València"


def test_json_is_still_the_default(client):
    r = client.get("/v1/towns/search", params={"q": "valencia"})
    assert isinstance(r.json(), list)


def test_unknown_format_returns_422(client):
    r = client.get("/v1/towns/search", params={"q": "valencia", "format": "xml"})
    assert r.status_code == 422
