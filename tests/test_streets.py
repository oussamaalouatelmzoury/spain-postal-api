def test_search_colon_in_valencia(client):
    r = client.get("/v1/streets/search", params={"q": "colon", "city": "valencia", "limit": 5})
    assert r.status_code == 200
    assert r.json()[0]["name"] == "COLON"
