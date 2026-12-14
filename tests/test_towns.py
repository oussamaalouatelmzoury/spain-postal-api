def test_search_valencia_returns_valencia_first(client):
    r = client.get("/v1/towns/search", params={"q": "valencia", "limit": 3})
    assert r.status_code == 200
    assert r.json()[0]["name"] == "València"


def test_search_is_case_and_accent_insensitive(client):
    for q in ["VALENCIA", "valència"]:
        r = client.get("/v1/towns/search", params={"q": q, "limit": 3})
        assert r.status_code == 200
        assert r.json()[0]["name"] == "València"


def test_sql_injection_is_harmless(client):
    r = client.get("/v1/towns/search", params={"q": "x' OR '1'='1", "limit": 50})
    assert r.status_code == 200
    assert len(r.json()) < 10


def test_nearest_to_valencia_centre(client):
    r = client.get("/v1/towns/nearest", params={"lat": 39.4699, "lon": -0.3763, "limit": 1})
    assert r.status_code == 200
    town = r.json()[0]
    assert town["name"] == "València"
    assert town["distance_km"] < 2


def test_nearest_to_pucol(client):
    # Same case as test 005 of the 2019 version, which only matched exact coordinates
    r = client.get("/v1/towns/nearest", params={"lat": 39.6163, "lon": -0.3032, "limit": 1})
    assert r.status_code == 200
    assert r.json()[0]["name"] == "Puçol"


def test_nearest_outside_spain_returns_422(client):
    r = client.get("/v1/towns/nearest", params={"lat": 51.5, "lon": -0.12})
    assert r.status_code == 422


def test_town_by_ine_code(client):
    r = client.get("/v1/towns/46250000000")
    assert r.status_code == 200
    assert r.json()["name"] == "València"


def test_unknown_ine_code_returns_404(client):
    r = client.get("/v1/towns/99999999999")
    assert r.status_code == 404
    assert r.json()["error"]["code"] == "not_found"
