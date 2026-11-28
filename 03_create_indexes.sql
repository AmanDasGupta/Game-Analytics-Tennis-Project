-- 03_create_indexes.sql
-- Performance and analytical indexing strategy for Tennis Analytics

-- Foreign key indexes
CREATE INDEX IF NOT EXISTS idx_competitions_category_id ON competitions(category_id);
CREATE INDEX IF NOT EXISTS idx_competitions_parent_id ON competitions(parent_id);
CREATE INDEX IF NOT EXISTS idx_venues_complex_id ON venues(complex_id);
CREATE INDEX IF NOT EXISTS idx_competitor_rankings_competitor_id ON competitor_rankings(competitor_id);

-- Filter & Analytical query indexes
CREATE INDEX IF NOT EXISTS idx_competitions_type ON competitions(type);
CREATE INDEX IF NOT EXISTS idx_competitions_gender ON competitions(gender);
CREATE INDEX IF NOT EXISTS idx_venues_country_name ON venues(country_name);
CREATE INDEX IF NOT EXISTS idx_venues_country_code ON venues(country_code);
CREATE INDEX IF NOT EXISTS idx_competitors_country ON competitors(country);
CREATE INDEX IF NOT EXISTS idx_competitors_name ON competitors(name);
CREATE INDEX IF NOT EXISTS idx_competitor_rankings_lookup ON competitor_rankings(tour, year, week, rank);
CREATE INDEX IF NOT EXISTS idx_competitor_rankings_points ON competitor_rankings(points DESC);
