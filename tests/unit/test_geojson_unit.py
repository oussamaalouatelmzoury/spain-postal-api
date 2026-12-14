import json

from pydantic import BaseModel

from app.geojson import geojson_response, town_feature

VALENCIA = {
    "name": "València",
    "ine_code": "46250000000",
    "province": {"id": 46, "name": "Valencia/València"},
    "lat": 39.47,
    "lon": -0.37,
    "postal_codes": ["46001"],
}


def test_coordinates_are_lon_lat():
    feature = town_feature(VALENCIA)
    assert feature["type"] == "Feature"
    assert feature["geometry"] == {"type": "Point", "coordinates": [-0.37, 39.47]}


def test_other_fields_go_to_properties():
    props = town_feature(VALENCIA)["properties"]
    assert props["name"] == "València"
    assert "lat" not in props and "lon" not in props


def test_town_without_coordinates_has_null_geometry():
    feature = town_feature({**VALENCIA, "lat": None, "lon": None})
    assert feature["geometry"] is None


def test_accepts_pydantic_models():
    class Point(BaseModel):
        name: str
        lat: float
        lon: float

    feature = town_feature(Point(name="X", lat=1.0, lon=2.0))
    assert feature["geometry"]["coordinates"] == [2.0, 1.0]
    assert feature["properties"] == {"name": "X"}


def test_input_is_not_mutated():
    town = dict(VALENCIA)
    town_feature(town)
    assert "lat" in town


def test_response_is_a_feature_collection():
    response = geojson_response([VALENCIA, VALENCIA])
    assert response.media_type == "application/geo+json"
    body = json.loads(response.body)
    assert body["type"] == "FeatureCollection"
    assert len(body["features"]) == 2
