def test_there_are_52_provinces(client):
    r = client.get("/v1/provinces")
    assert r.status_code == 200
    assert len(r.json()) == 52


def test_valencia_is_in_provinces(client):
    expected = {"id": 46, "name": "Valencia/València"}
    r = client.get("/v1/provinces")
    assert r.status_code == 200
    assert expected in r.json()


def test_towns_in_castellon_belong_to_province_12(client):
    r = client.get("/v1/provinces/12/towns")
    assert r.status_code == 200
    towns = r.json()
    assert towns
    assert all(t["province"]["id"] == 12 for t in towns)


def test_province_out_of_range_returns_422(client):
    r = client.get("/v1/provinces/99/towns")
    assert r.status_code == 422
