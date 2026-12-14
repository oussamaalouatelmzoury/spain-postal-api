PROVINCES = "SELECT province_id, name FROM provinces ORDER BY name"

TOWN_SELECT = """
SELECT t.name, t.ine_code, t.lat, t.lon,
       p.province_id, p.name AS province_name,
       array_agg(pc.postal_code ORDER BY pc.postal_code) AS postal_codes
FROM towns t
JOIN provinces p USING (province_id)
JOIN postal_codes pc USING (province_id, town_id)
"""

TOWNS_BY_PROVINCE = (
    TOWN_SELECT
    + """
WHERE t.province_id = $1
GROUP BY t.province_id, t.town_id, p.province_id
ORDER BY t.name, t.town_id
LIMIT $2 OFFSET $3
"""
)

COUNT_TOWNS_BY_PROVINCE = """
SELECT count(DISTINCT town_id) FROM postal_codes WHERE province_id = $1
"""

TOWN_BY_INE = (
    TOWN_SELECT
    + """
WHERE t.ine_code = $1
GROUP BY t.province_id, t.town_id, p.province_id
"""
)

TOWNS_BY_POSTAL_CODE = (
    TOWN_SELECT
    + """
WHERE (t.province_id, t.town_id) IN (
  SELECT province_id, town_id FROM postal_codes WHERE postal_code = $1
)
GROUP BY t.province_id, t.town_id, p.province_id
ORDER BY t.name
"""
)

SEARCH_TOWNS = (
    TOWN_SELECT
    + """
WHERE (norm(t.name) % norm($1)
       OR norm(t.name) LIKE '%' || norm($1) || '%')
  AND ($2::smallint IS NULL OR t.province_id = $2)
GROUP BY t.province_id, t.town_id, p.province_id
ORDER BY (norm(t.name) = norm($1)) DESC,
         (norm(t.name) LIKE norm($1) || '%') DESC,
         similarity(norm(t.name), norm($1)) DESC,
         t.name, t.town_id
LIMIT $3 OFFSET $4
"""
)

NEAREST_TOWNS = """
WITH point AS (
  SELECT ST_SetSRID(ST_MakePoint($2, $1), 4326)::geography AS g
),
nearest AS (
  SELECT t.province_id, t.town_id,
         ST_Distance(t.geog, point.g) / 1000 AS distance_km
  FROM towns t, point
  WHERE t.geog IS NOT NULL
    AND ($4::float IS NULL OR ST_DWithin(t.geog, point.g, $4 * 1000))
  ORDER BY t.geog <-> point.g
  LIMIT $3
)
SELECT n.distance_km, t.name, t.ine_code, t.lat, t.lon,
       p.province_id, p.name AS province_name,
       array_agg(pc.postal_code ORDER BY pc.postal_code) AS postal_codes
FROM nearest n
JOIN towns t USING (province_id, town_id)
JOIN provinces p USING (province_id)
JOIN postal_codes pc USING (province_id, town_id)
GROUP BY n.distance_km, t.province_id, t.town_id, p.province_id
ORDER BY n.distance_km
"""

STREETS_BY_POSTAL_CODE = """
SELECT postal_code, name, street_type, kind, city
FROM streets
WHERE postal_code = $1
  AND ($2::text IS NULL OR kind = $2)
ORDER BY name
LIMIT $3 OFFSET $4
"""

SEARCH_STREETS = """
SELECT postal_code, name, street_type, kind, city
FROM streets
WHERE (norm(name) % norm($1) OR norm(name) LIKE '%' || norm($1) || '%')
  AND ($2::text IS NULL OR norm(city) LIKE '%' || norm($2) || '%')
ORDER BY (norm(name) = norm($1)) DESC,
         (norm(name) LIKE norm($1) || '%') DESC,
         similarity(norm(name), norm($1)) DESC,
         name
LIMIT $3
"""

AUTOCOMPLETE_TOWNS = """
SELECT t.ine_code, t.name, p.name AS province
FROM towns t
JOIN provinces p USING (province_id)
LEFT JOIN postal_codes pc USING (province_id, town_id)
WHERE norm(t.name) LIKE norm($1) || '%'
GROUP BY t.province_id, t.town_id, p.name
ORDER BY count(pc.postal_code) DESC, length(t.name), t.name
LIMIT $2
"""

BBOX_FILTER = """
WHERE t.lat BETWEEN $1 AND $3
  AND t.lon BETWEEN $2 AND $4
"""

TOWNS_IN_BBOX = (
    TOWN_SELECT
    + BBOX_FILTER
    + """
GROUP BY t.province_id, t.town_id, p.province_id
ORDER BY count(pc.postal_code) DESC, t.name, t.town_id
LIMIT $5
"""
)

COUNT_TOWNS_IN_BBOX = (
    "SELECT count(*) FROM towns t"
    + BBOX_FILTER
    + """
  AND EXISTS (
    SELECT 1 FROM postal_codes pc
    WHERE pc.province_id = t.province_id AND pc.town_id = t.town_id
  )
"""
)
