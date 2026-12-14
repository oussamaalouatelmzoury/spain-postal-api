import pytest

from app.exceptions import NotFoundError
from app.services import postal_codes, towns

ROW = {
    "name": "València",
    "ine_code": "46250000000",
    "province_id": 46,
    "province_name": "Valencia/València",
    "lat": 39.47,
    "lon": -0.37,
    "postal_codes": ["46001", "46002"],
    "distance_km": 0.6134,
}


class FakeConn:
    """Stands in for an asyncpg connection: returns canned rows and records each call."""

    def __init__(self, rows):
        self.rows = rows
        self.calls = []

    async def fetch(self, query, *args):
        self.calls.append(args)
        return self.rows

    async def fetchrow(self, query, *args):
        self.calls.append(args)
        return self.rows[0] if self.rows else None


def test_to_town_nests_the_province():
    town = towns.to_town(ROW)
    assert town["province"] == {"id": 46, "name": "Valencia/València"}
    assert "province_id" not in town


@pytest.mark.anyio
async def test_nearest_rounds_distance_to_two_decimals():
    result = await towns.nearest(FakeConn([ROW]), 39.47, -0.37, 5, None)
    assert result[0]["distance_km"] == 0.61


@pytest.mark.anyio
async def test_reverse_asks_for_one_town_within_the_radius():
    conn = FakeConn([ROW])
    await towns.reverse(conn, 39.47, -0.37)
    assert conn.calls == [(39.47, -0.37, 1, towns.REVERSE_RADIUS_KM)]


@pytest.mark.anyio
async def test_reverse_with_no_town_raises_not_found():
    with pytest.raises(NotFoundError):
        await towns.reverse(FakeConn([]), 40.0, 0.5)


@pytest.mark.anyio
async def test_unknown_ine_code_raises_not_found():
    with pytest.raises(NotFoundError, match="99999999999"):
        await towns.by_ine_code(FakeConn([]), "99999999999")


@pytest.mark.anyio
async def test_postal_code_takes_province_from_its_towns():
    result = await postal_codes.get(FakeConn([ROW]), "46001")
    assert result["province"]["id"] == 46
    assert [t["name"] for t in result["towns"]] == ["València"]


@pytest.mark.anyio
async def test_unknown_postal_code_raises_not_found():
    with pytest.raises(NotFoundError):
        await postal_codes.get(FakeConn([]), "99999")
