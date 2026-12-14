def test_province_towns_are_paginated(client):
    r = client.get("/v1/provinces/12/towns", params={"limit": 10})
    assert r.status_code == 200
    assert len(r.json()) == 10
    assert int(r.headers["x-total-count"]) > 10


def test_province_pages_do_not_overlap(client):
    page1 = client.get("/v1/provinces/12/towns", params={"limit": 10, "offset": 0}).json()
    page2 = client.get("/v1/provinces/12/towns", params={"limit": 10, "offset": 10}).json()
    codes1 = {t["ine_code"] for t in page1}
    codes2 = {t["ine_code"] for t in page2}
    assert codes1.isdisjoint(codes2)


def test_total_count_matches_all_towns(client):
    r = client.get("/v1/provinces/12/towns", params={"limit": 500})
    assert len(r.json()) == int(r.headers["x-total-count"])


def test_offset_past_the_end_returns_empty_list(client):
    r = client.get("/v1/provinces/12/towns", params={"offset": 10000})
    assert r.json() == []
    assert int(r.headers["x-total-count"]) > 0


def test_geojson_keeps_total_count(client):
    r = client.get("/v1/provinces/12/towns", params={"limit": 5, "format": "geojson"})
    assert len(r.json()["features"]) == 5
    assert "x-total-count" in r.headers


def test_search_offset_shifts_results(client):
    first_two = client.get("/v1/towns/search", params={"q": "valencia", "limit": 2}).json()
    second = client.get(
        "/v1/towns/search", params={"q": "valencia", "limit": 1, "offset": 1}
    ).json()
    assert second[0]["ine_code"] == first_two[1]["ine_code"]


def test_negative_offset_returns_422(client):
    r = client.get("/v1/towns/search", params={"q": "valencia", "offset": -1})
    assert r.status_code == 422
