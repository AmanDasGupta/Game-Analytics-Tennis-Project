-- 04_validation_queries.sql
-- Comprehensive data integrity validation queries for Tennis Analytics

-- 1. Table row counts reconciliation
SELECT 'categories' AS table_name, COUNT(*) AS row_count FROM categories
UNION ALL
SELECT 'competitions', COUNT(*) FROM competitions
UNION ALL
SELECT 'complexes', COUNT(*) FROM complexes
UNION ALL
SELECT 'venues', COUNT(*) FROM venues
UNION ALL
SELECT 'competitors', COUNT(*) FROM competitors
UNION ALL
SELECT 'competitor_rankings', COUNT(*) FROM competitor_rankings;

-- 2. Check for duplicate primary keys (all must return 0)
SELECT 'categories duplicate PK' AS check_name, COUNT(*) - COUNT(DISTINCT category_id) AS dup_count FROM categories
UNION ALL
SELECT 'competitions duplicate PK', COUNT(*) - COUNT(DISTINCT competition_id) FROM competitions
UNION ALL
SELECT 'complexes duplicate PK', COUNT(*) - COUNT(DISTINCT complex_id) FROM complexes
UNION ALL
SELECT 'venues duplicate PK', COUNT(*) - COUNT(DISTINCT venue_id) FROM venues
UNION ALL
SELECT 'competitors duplicate PK', COUNT(*) - COUNT(DISTINCT competitor_id) FROM competitors
UNION ALL
SELECT 'competitor_rankings duplicate PK', COUNT(*) - COUNT(DISTINCT rank_id) FROM competitor_rankings;

-- 3. Foreign key referential integrity checks (all must return 0)
-- 3a. Orphaned competitions (category_id not in categories)
SELECT c.competition_id, c.category_id 
FROM competitions c 
LEFT JOIN categories cat ON c.category_id = cat.category_id 
WHERE cat.category_id IS NULL;

-- 3b. Orphaned competitions (parent_id not in competitions)
SELECT c.competition_id, c.parent_id 
FROM competitions c 
LEFT JOIN competitions p ON c.parent_id = p.competition_id 
WHERE c.parent_id IS NOT NULL AND p.competition_id IS NULL;

-- 3c. Orphaned venues (complex_id not in complexes)
SELECT v.venue_id, v.complex_id 
FROM venues v 
LEFT JOIN complexes comp ON v.complex_id = comp.complex_id 
WHERE comp.complex_id IS NULL;

-- 3d. Orphaned rankings (competitor_id not in competitors)
SELECT r.rank_id, r.competitor_id 
FROM competitor_rankings r 
LEFT JOIN competitors c ON r.competitor_id = c.competitor_id 
WHERE c.competitor_id IS NULL;

-- 4. Check for duplicate weekly ranking snapshots
SELECT competitor_id, tour, year, week, COUNT(*) 
FROM competitor_rankings 
GROUP BY competitor_id, tour, year, week 
HAVING COUNT(*) > 1;

-- 5. Validate Null handling for neutral competitors
SELECT COUNT(*) AS neutral_competitors_count,
       COUNT(*) FILTER (WHERE country_code IS NULL) AS missing_country_code_count
FROM competitors 
WHERE country = 'Neutral';

-- 6. Check ranking tour distribution
SELECT tour, gender, year, week, COUNT(*) AS ranking_records, MIN(rank) AS min_rank, MAX(rank) AS max_rank
FROM competitor_rankings
GROUP BY tour, gender, year, week;
