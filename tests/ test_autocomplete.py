def test_autocomplete_val_returns_valencia_first(client):
    r = client.get("/v1/autocomplete", params={"q": "val"})
    assert r.status_code == 200
    assert r.json()[0]["name"] == "València"


def test_autocomplete_alcala_includes_alcala_de_henares(client):
    r = client.get("/v1/autocomplete", params={"q": "alcala"})
    assert r.status_code == 200
    names = [t["name"] for t in r.json()]
    assert "Alcalá de Henares" in names


def test_autocomplete_too_short_returns_422(client):
    r = client.get("/v1/autocomplete", params={"q": "v"})
    assert r.status_code == 422


def test_autocomplete_respects_limit(client):
    r = client.get("/v1/autocomplete", params={"q": "val", "limit": 3})
    assert r.status_code == 200
    assert len(r.json()) <= 3
