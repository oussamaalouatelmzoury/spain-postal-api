CREATE EXTENSION IF NOT EXISTS postgis;
CREATE EXTENSION IF NOT EXISTS pg_trgm;
CREATE EXTENSION IF NOT EXISTS unaccent;

CREATE OR REPLACE FUNCTION norm(text) RETURNS text
  LANGUAGE sql IMMUTABLE PARALLEL SAFE
  AS $$ SELECT lower(public.unaccent('public.unaccent', $1)) $$;

CREATE TABLE IF NOT EXISTS provinces (
  province_id smallint PRIMARY KEY,
  name        text NOT NULL
);

CREATE TABLE IF NOT EXISTS towns (
  province_id smallint REFERENCES provinces,
  town_id     smallint,
  name        text NOT NULL,
  ine_code    varchar(11) NOT NULL UNIQUE CHECK (ine_code ~ '^\d{11}$'),
  lat         double precision,
  lon         double precision,
  geog        geography(Point, 4326)
              GENERATED ALWAYS AS (ST_SetSRID(ST_MakePoint(lon, lat), 4326)::geography) STORED,
  PRIMARY KEY (province_id, town_id)
);

CREATE INDEX IF NOT EXISTS towns_name_trgm_idx ON towns USING gin (norm(name) gin_trgm_ops);
CREATE INDEX IF NOT EXISTS towns_geog_idx ON towns USING gist (geog);

CREATE TABLE IF NOT EXISTS postal_codes (
  postal_code varchar(5) CHECK (postal_code ~ '^\d{5}$'),
  province_id smallint,
  town_id     smallint,
  PRIMARY KEY (postal_code, province_id, town_id),
  FOREIGN KEY (province_id, town_id) REFERENCES towns
);

CREATE INDEX IF NOT EXISTS postal_codes_town_idx ON postal_codes (province_id, town_id);

CREATE TABLE IF NOT EXISTS streets (
  id          serial PRIMARY KEY,
  postal_code varchar(5) NOT NULL CHECK (postal_code ~ '^\d{5}$'),
  name        text NOT NULL,
  street_type text,
  kind        text NOT NULL CHECK (kind IN ('street', 'locality')),
  city        text NOT NULL
);

CREATE INDEX IF NOT EXISTS streets_postal_code_idx ON streets (postal_code);
CREATE INDEX IF NOT EXISTS streets_name_trgm_idx ON streets USING gin (norm(name) gin_trgm_ops);

CREATE INDEX IF NOT EXISTS towns_name_prefix_idx ON towns (norm(name) text_pattern_ops);

CREATE INDEX IF NOT EXISTS towns_lat_lon_idx ON towns (lat, lon);
