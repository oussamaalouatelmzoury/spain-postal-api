def test_postal_code_46001_is_valencia(client):
    r = client.get("/v1/postal-codes/46001")
    assert r.status_code == 200
    data = r.json()
    assert data["province"]["id"] == 46
    assert any(t["name"] == "València" for t in data["towns"])


def test_postal_code_must_have_5_digits(client):
    r = client.get("/v1/postal-codes/4600")
    assert r.status_code == 422


def test_unknown_postal_code_returns_404(client):
    r = client.get("/v1/postal-codes/99999")
    assert r.status_code == 404


def test_streets_of_46001(client):
    r = client.get("/v1/postal-codes/46001/streets", params={"limit": 5})
    assert r.status_code == 200
    streets = r.json()
    assert len(streets) == 5
    assert all(s["postal_code"] == "46001" for s in streets)


def test_invalid_street_kind_returns_422(client):
    r = client.get("/v1/postal-codes/46001/streets", params={"kind": "foo"})
    assert r.status_code == 422
