from fastapi.responses import JSONResponse

GEOJSON_RESPONSE = {
    200: {
        "content": {"application/geo+json": {}},
        "description": "A GeoJSON FeatureCollection when `format=geojson`",
    }
}


def town_feature(town) -> dict:
    data = town.model_dump() if hasattr(town, "model_dump") else dict(town)
    lat, lon = data.pop("lat"), data.pop("lon")
    geometry = None if lat is None else {"type": "Point", "coordinates": [lon, lat]}
    return {"type": "Feature", "geometry": geometry, "properties": data}


def geojson_response(towns) -> JSONResponse:
    body = {"type": "FeatureCollection", "features": [town_feature(t) for t in towns]}
    return JSONResponse(body, media_type="application/geo+json")
