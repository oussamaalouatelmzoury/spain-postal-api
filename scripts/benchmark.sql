-- Query performance with and without indexes.
-- Run: docker compose exec -T db psql -U postal -d postal < scripts/benchmark.sql
-- Indexes are disabled per session with planner settings; nothing is dropped.

\pset pager off

-- Warm-up: load the PostGIS library first, so its one-off load time is not measured
SELECT name FROM towns
ORDER BY geog <-> ST_SetSRID(ST_MakePoint(-0.3763, 39.4699), 4326)::geography
LIMIT 5 \g /dev/null

\echo '\n=== 1. Street fuzzy search, 156k rows (pg_trgm GIN) ==='
\echo '--- with index'
EXPLAIN (ANALYZE, COSTS OFF, SUMMARY ON)
SELECT name FROM streets WHERE norm(name) % norm('gran via') LIMIT 10;

\echo '\n=== 2. Streets by postal code (B-tree) ==='
\echo '--- with index'
EXPLAIN (ANALYZE, COSTS OFF, SUMMARY ON)
SELECT name FROM streets WHERE postal_code = '46001';

\echo '\n=== 3. Nearest 5 towns (PostGIS GiST, KNN) ==='
\echo '--- with index'
EXPLAIN (ANALYZE, COSTS OFF, SUMMARY ON)
SELECT name FROM towns
ORDER BY geog <-> ST_SetSRID(ST_MakePoint(-0.3763, 39.4699), 4326)::geography
LIMIT 5;

\echo '\n=== 4. Autocomplete prefix (B-tree text_pattern_ops) ==='
\echo '--- with index'
EXPLAIN (ANALYZE, COSTS OFF, SUMMARY ON)
SELECT name FROM towns WHERE norm(name) LIKE 'val%';

-- Same queries with index scans disabled ------------------------------------
SET enable_indexscan = off;
SET enable_bitmapscan = off;
SET enable_indexonlyscan = off;

\echo '\n=== 1. Street fuzzy search ==='
\echo '--- WITHOUT index'
EXPLAIN (ANALYZE, COSTS OFF, SUMMARY ON)
SELECT name FROM streets WHERE norm(name) % norm('gran via') LIMIT 10;

\echo '\n=== 2. Streets by postal code ==='
\echo '--- WITHOUT index'
EXPLAIN (ANALYZE, COSTS OFF, SUMMARY ON)
SELECT name FROM streets WHERE postal_code = '46001';

\echo '\n=== 3. Nearest 5 towns ==='
\echo '--- WITHOUT index'
EXPLAIN (ANALYZE, COSTS OFF, SUMMARY ON)
SELECT name FROM towns
ORDER BY geog <-> ST_SetSRID(ST_MakePoint(-0.3763, 39.4699), 4326)::geography
LIMIT 5;

\echo '\n=== 4. Autocomplete prefix ==='
\echo '--- WITHOUT index'
EXPLAIN (ANALYZE, COSTS OFF, SUMMARY ON)
SELECT name FROM towns WHERE norm(name) LIKE 'val%';

RESET ALL;
