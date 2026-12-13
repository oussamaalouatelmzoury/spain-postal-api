from app.rate_limit import _hits


def test_rate_limit_returns_429(client):
    _hits.clear()
    codes = [client.get("/v1/provinces").status_code for _ in range(61)]
    _hits.clear()
    assert codes[:60] == [200] * 60
    assert codes[-1] == 429


def test_health_is_not_rate_limited(client):
    _hits.clear()
    codes = [client.get("/health").status_code for _ in range(70)]
    assert codes == [200] * 70
