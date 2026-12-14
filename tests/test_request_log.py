def test_response_has_request_id(client):
    r = client.get("/v1/provinces")
    assert r.status_code == 200
    assert len(r.headers["x-request-id"]) == 32


def test_request_id_is_propagated(client):
    r = client.get("/v1/provinces", headers={"X-Request-ID": "abc123"})
    assert r.headers["x-request-id"] == "abc123"


def test_error_responses_also_have_request_id(client):
    r = client.get("/v1/postal-codes/99999")
    assert r.status_code == 404
    assert "x-request-id" in r.headers
