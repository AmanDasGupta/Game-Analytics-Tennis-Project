-- 02_create_tables.sql
-- Schema DDL for Tennis Analytics relational database
-- Defines 6 core normalized tables with primary keys, foreign keys, constraints, and check invariants.

-- 1. categories
CREATE TABLE IF NOT EXISTS categories (
    category_id VARCHAR(50) PRIMARY KEY,
    category_name VARCHAR(100) NOT NULL
);

-- 2. competitions
CREATE TABLE IF NOT EXISTS competitions (
    competition_id VARCHAR(50) PRIMARY KEY,
    competition_name VARCHAR(100) NOT NULL,
    parent_id VARCHAR(50) NULL,
    type VARCHAR(30) NOT NULL,
    gender VARCHAR(20) NOT NULL,
    category_id VARCHAR(50) NOT NULL,
    CONSTRAINT fk_competitions_category 
        FOREIGN KEY (category_id) REFERENCES categories(category_id) 
        ON DELETE RESTRICT
);

-- parent_id is retained as a logical upstream series reference.
-- 6,095 values in this Sportradar endpoint point to master series IDs that are
-- outside the current competitions feed. A self-FK (even NOT VALID) still
-- rejects new rows on INSERT, so this column is intentionally not constrained.
-- Drop the legacy constraint on existing databases as well as fresh setups.
ALTER TABLE competitions DROP CONSTRAINT IF EXISTS fk_competitions_parent;

-- 3. complexes
CREATE TABLE IF NOT EXISTS complexes (
    complex_id VARCHAR(50) PRIMARY KEY,
    complex_name VARCHAR(100) NOT NULL
);

-- 4. venues
CREATE TABLE IF NOT EXISTS venues (
    venue_id VARCHAR(50) PRIMARY KEY,
    venue_name VARCHAR(100) NOT NULL,
    city_name VARCHAR(100) NOT NULL,
    country_name VARCHAR(100) NOT NULL,
    country_code CHAR(3) NOT NULL,
    timezone VARCHAR(100) NOT NULL,
    complex_id VARCHAR(50) NOT NULL,
    CONSTRAINT fk_venues_complex 
        FOREIGN KEY (complex_id) REFERENCES complexes(complex_id) 
        ON DELETE RESTRICT
);

-- 5. competitors
CREATE TABLE IF NOT EXISTS competitors (
    competitor_id VARCHAR(50) PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    country VARCHAR(100) NOT NULL,
    country_code CHAR(3) NULL,
    abbreviation VARCHAR(20) NOT NULL
);

-- 6. competitor_rankings
CREATE TABLE IF NOT EXISTS competitor_rankings (
    rank_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    competitor_id VARCHAR(50) NOT NULL,
    rank INTEGER NOT NULL,
    movement INTEGER NOT NULL,
    points INTEGER NOT NULL,
    competitions_played INTEGER NOT NULL,
    tour VARCHAR(10) NOT NULL,
    gender VARCHAR(20) NOT NULL,
    year INTEGER NOT NULL,
    week INTEGER NOT NULL,
    collected_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT fk_rankings_competitor 
        FOREIGN KEY (competitor_id) REFERENCES competitors(competitor_id) 
        ON DELETE RESTRICT,
    CONSTRAINT uq_competitor_rankings_snapshot 
        UNIQUE (competitor_id, tour, year, week),
    CONSTRAINT chk_rank_positive 
        CHECK (rank > 0),
    CONSTRAINT chk_points_non_negative 
        CHECK (points >= 0),
    CONSTRAINT chk_competitions_played_non_negative 
        CHECK (competitions_played >= 0),
    CONSTRAINT chk_week_range 
        CHECK (week >= 1 AND week <= 53),
    CONSTRAINT chk_year_valid 
        CHECK (year >= 1900 AND year <= 2100)
);
