def test_reverse_valencia_centre(client):
    r = client.get("/v1/reverse", params={"lat": 39.4699, "lon": -0.3763})
    assert r.status_code == 200
    assert r.json()["name"] == "València"


def test_reverse_in_the_sea_returns_404(client):
    r = client.get("/v1/reverse", params={"lat": 39.4, "lon": 1.5})
    assert r.status_code == 404


def test_reverse_outside_spain_returns_422(client):
    r = client.get("/v1/reverse", params={"lat": 51.5, "lon": 0.12})
    assert r.status_code == 422
