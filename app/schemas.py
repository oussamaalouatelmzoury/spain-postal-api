from pydantic import BaseModel


class Province(BaseModel):
    id: int
    name: str


class Town(BaseModel):
    name: str
    ine_code: str
    province: Province
    lat: float | None
    lon: float | None
    postal_codes: list[str]


class NearbyTown(Town):
    distance_km: float


class PostalCode(BaseModel):
    postal_code: str
    province: Province
    towns: list[Town]


class Street(BaseModel):
    postal_code: str
    name: str
    street_type: str | None
    kind: str
    city: str


class Suggestion(BaseModel):
    ine_code: str
    name: str
    province: str
