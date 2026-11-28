"""Analytical SQL queries library for Streamlit Tennis Analytics Dashboard.

Directly integrates the 32 validated analytical queries from Phase 3,
providing parameterized, cached execution for all five dashboard pages.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple
import pandas as pd

from dashboard.database import run_cached_query


# =============================================================================
# 1. EXECUTIVE OVERVIEW & KPI QUERIES (Mapped to Q21, Q24, Q27)
# =============================================================================

def get_executive_kpis() -> Dict[str, Any]:
    """Retrieve high-level KPIs across Competitions, Venues, and Players.
    
    Mapped to:
        - Q21: Total competitions (6,743), total categories (18)
        - Q24: Total complexes (789), total venues (4,196), countries (79)
        - Q27: Total ranked players (1,000), ATP (500), WTA (500), Neutral (48)
    """
    sql = """
        SELECT 
            (SELECT COUNT(*) FROM competitions) AS total_competitions,
            (SELECT COUNT(DISTINCT category_id) FROM competitions) AS total_categories,
            (SELECT COUNT(*) FROM complexes) AS total_complexes,
            (SELECT COUNT(*) FROM venues) AS total_venues,
            (SELECT COUNT(DISTINCT country_name) FROM venues) AS total_venue_countries,
            (SELECT COUNT(DISTINCT competitor_id) FROM competitor_rankings) AS total_players,
            (SELECT COUNT(DISTINCT country) FROM competitors WHERE country <> 'Neutral') AS total_player_countries,
            (SELECT MAX(points) FROM competitor_rankings) AS highest_ranking_points,
            (SELECT string_agg(c.name, ', ' ORDER BY c.name)
               FROM competitors c
               JOIN competitor_rankings r ON r.competitor_id = c.competitor_id
              WHERE r.points = (SELECT MAX(points) FROM competitor_rankings)
            ) AS highest_point_competitors,
            (SELECT COUNT(*) FROM competitor_rankings WHERE tour = 'ATP') AS atp_players,
            (SELECT COUNT(*) FROM competitor_rankings WHERE tour = 'WTA') AS wta_players,
            (SELECT COUNT(*) FROM competitors WHERE country = 'Neutral') AS neutral_players;
    """
    df = run_cached_query(sql)
    if not df.empty:
        return df.iloc[0].to_dict()
    return {}


# =============================================================================
# 2. COMPETITION ANALYTICS QUERIES (Mapped to Q01 - Q07, Q21 - Q23)
# =============================================================================

def get_competitions_by_category() -> pd.DataFrame:
    """Retrieve competition count grouped by category.
    
    Mapped to: Q02
    """
    sql = """
        SELECT 
            cat.category_name,
            COUNT(c.competition_id) AS competition_count
        FROM categories cat
        LEFT JOIN competitions c ON cat.category_id = c.category_id
        GROUP BY cat.category_name
        ORDER BY competition_count DESC;
    """
    return run_cached_query(sql)


def get_competition_format_distribution() -> pd.DataFrame:
    """Retrieve cross-tabulation of competition format types by circuit category.
    
    Mapped to: Q06
    """
    sql = """
        SELECT 
            cat.category_name,
            c.type AS competition_type,
            COUNT(*) AS total_competitions
        FROM competitions c
        JOIN categories cat ON c.category_id = cat.category_id
        GROUP BY cat.category_name, c.type
        ORDER BY cat.category_name, total_competitions DESC;
    """
    return run_cached_query(sql)


def get_format_gender_cross_tab() -> pd.DataFrame:
    """Retrieve format and gender matrix with percentage proportions.
    
    Mapped to: Q22
    """
    sql = """
        SELECT 
            type AS competition_format,
            gender,
            COUNT(*) AS competition_count,
            ROUND(COUNT(*)::numeric * 100.0 / SUM(COUNT(*)) OVER (), 2) AS pct_of_total
        FROM competitions
        GROUP BY type, gender
        ORDER BY competition_count DESC;
    """
    return run_cached_query(sql)


def get_doubles_competition_stats() -> Dict[str, Any]:
    """Calculate summary statistics for doubles vs singles competitions.
    
    Mapped to: Q03
    """
    sql = """
        SELECT 
            COUNT(*) AS total_competitions,
            COUNT(*) FILTER (WHERE type = 'doubles') AS doubles_count,
            COUNT(*) FILTER (WHERE type = 'mixed_doubles') AS mixed_doubles_count,
            COUNT(*) FILTER (WHERE type = 'mixed') AS mixed_competition_count,
            COUNT(*) FILTER (WHERE type = 'singles') AS singles_count,
            ROUND(
                COUNT(*) FILTER (WHERE type = 'doubles')::numeric * 100.0 /
                NULLIF(COUNT(*) FILTER (WHERE type IN ('singles', 'doubles')), 0), 1
            ) AS doubles_percentage
        FROM competitions;
    """
    df = run_cached_query(sql)
    return df.iloc[0].to_dict() if not df.empty else {}


def get_competition_hierarchy_audit() -> pd.DataFrame:
    """Audit roots, the one local parent link, and external parent-series IDs.

    Mapped to: Q23. External parent IDs are upstream references absent from this feed.
    """
    sql = """
        SELECT
            CASE
                WHEN c.parent_id IS NULL THEN 'Root Tournament (No Parent)'
                WHEN p.competition_id IS NOT NULL THEN 'Sub-Tournament (Local Parent)'
                ELSE 'Sub-Tournament (External Series ID)'
            END AS hierarchy_status,
            COUNT(*) AS competition_count,
            ROUND(COUNT(*)::numeric * 100.0 / (SELECT COUNT(*) FROM competitions), 2) AS percentage
        FROM competitions c
        LEFT JOIN competitions p ON c.parent_id = p.competition_id
        GROUP BY
            CASE
                WHEN c.parent_id IS NULL THEN 'Root Tournament (No Parent)'
                WHEN p.competition_id IS NOT NULL THEN 'Sub-Tournament (Local Parent)'
                ELSE 'Sub-Tournament (External Series ID)'
            END
        ORDER BY competition_count DESC;
    """
    return run_cached_query(sql)

def get_root_competitions(category: Optional[str] = None, gender: Optional[str] = None) -> pd.DataFrame:
    """Retrieve top-level root competitions (parent_id IS NULL) with optional filters.
    
    Mapped to: Q07 (Parameterized)
    """
    conditions = ["c.parent_id IS NULL"]
    params: List[Any] = []
    
    if category and category != "All":
        conditions.append("cat.category_name = %s")
        params.append(category)
    if gender and gender != "All":
        conditions.append("c.gender = %s")
        params.append(gender)
        
    where_clause = " WHERE " + " AND ".join(conditions)
    sql = f"""
        SELECT 
            c.competition_id,
            c.competition_name,
            c.type,
            c.gender,
            cat.category_name
        FROM competitions c
        JOIN categories cat ON c.category_id = cat.category_id
        {where_clause}
        ORDER BY cat.category_name, c.competition_name;
    """
    return run_cached_query(sql, tuple(params) if params else None)


def search_competitions(
    category: Optional[str] = None,
    comp_type: Optional[str] = None,
    gender: Optional[str] = None,
    search_query: Optional[str] = None,
    limit: int = 100,
) -> pd.DataFrame:
    """Search and filter the complete competition catalog.
    
    Mapped to: Q01, Q04 (Parameterized)
    """
    conditions = ["1=1"]
    params: List[Any] = []

    if category and category != "All":
        conditions.append("cat.category_name = %s")
        params.append(category)
    if comp_type and comp_type != "All":
        conditions.append("c.type = %s")
        params.append(comp_type)
    if gender and gender != "All":
        conditions.append("c.gender = %s")
        params.append(gender)
    if search_query and search_query.strip():
        conditions.append("(c.competition_name ILIKE %s OR c.competition_id ILIKE %s)")
        term = f"%{search_query.strip()}%"
        params.extend([term, term])

    params.append(limit)
    where_clause = " WHERE " + " AND ".join(conditions)
    sql = f"""
        SELECT 
            c.competition_id,
            c.competition_name,
            c.type AS format,
            c.gender,
            cat.category_name,
            COALESCE(c.parent_id, 'None (Root)') AS parent_id
        FROM competitions c
        JOIN categories cat ON c.category_id = cat.category_id
        {where_clause}
        ORDER BY cat.category_name, c.competition_name
        LIMIT %s;
    """
    return run_cached_query(sql, tuple(params))


# =============================================================================
# 3. VENUE & COMPLEX ANALYTICS QUERIES (Mapped to Q08 - Q14, Q24 - Q26)
# =============================================================================

def get_venue_demographics_kpis() -> Dict[str, Any]:
    """Retrieve venue and complex demographic summary metrics.
    
    Mapped to: Q24
    """
    sql = """
        SELECT 
            (SELECT COUNT(*) FROM complexes) AS total_complexes,
            (SELECT COUNT(*) FROM venues) AS total_venues,
            COUNT(DISTINCT city_name) AS distinct_cities,
            COUNT(DISTINCT country_name) AS distinct_countries,
            COUNT(DISTINCT timezone) AS distinct_timezones
        FROM venues;
    """
    df = run_cached_query(sql)
    return df.iloc[0].to_dict() if not df.empty else {}


def get_complex_capacity_stats() -> Dict[str, Any]:
    """Retrieve complex court distribution and statistical averages.
    
    Mapped to: Q25
    """
    sql = """
        WITH ComplexStats AS (
            SELECT 
                c.complex_id,
                COUNT(v.venue_id) AS court_count
            FROM complexes c
            LEFT JOIN venues v ON c.complex_id = v.complex_id
            GROUP BY c.complex_id
        )
        SELECT 
            COUNT(*) AS total_complexes,
            SUM(court_count) AS total_venues,
            ROUND(AVG(court_count), 2) AS avg_venues_per_complex,
            MIN(court_count) AS min_venues_per_complex,
            MAX(court_count) AS max_venues_per_complex,
            COUNT(*) FILTER (WHERE court_count = 0) AS complexes_with_zero_venues,
            COUNT(*) FILTER (WHERE court_count = 1) AS single_court_complexes,
            COUNT(*) FILTER (WHERE court_count > 1) AS multi_court_complexes
        FROM ComplexStats;
    """
    df = run_cached_query(sql)
    return df.iloc[0].to_dict() if not df.empty else {}


def get_venues_by_country(limit: int = 20) -> pd.DataFrame:
    """Retrieve top countries by total tennis courts and facilities.
    
    Mapped to: Q13
    """
    sql = """
        SELECT 
            country_name,
            country_code,
            COUNT(venue_id) AS total_venues,
            COUNT(DISTINCT complex_id) AS total_complexes
        FROM venues
        GROUP BY country_name, country_code
        ORDER BY total_venues DESC, country_name
        LIMIT %s;
    """
    return run_cached_query(sql, (limit,))


def get_top_complexes_by_courts(limit: int = 15) -> pd.DataFrame:
    """Ranks individual facilities by court capacity using (complex_id, complex_name).
    
    Mapped to: Q09, Q12
    """
    sql = """
        SELECT 
            comp.complex_id,
            comp.complex_name,
            v.country_name,
            v.city_name,
            COUNT(v.venue_id) AS court_count
        FROM complexes comp
        JOIN venues v ON comp.complex_id = v.complex_id
        GROUP BY comp.complex_id, comp.complex_name, v.country_name, v.city_name
        ORDER BY court_count DESC, comp.complex_name
        LIMIT %s;
    """
    return run_cached_query(sql, (limit,))


def get_zero_court_complexes(limit: int = 50) -> pd.DataFrame:
    """Retrieve complexes that have zero courts in the feed.
    
    Mapped to: Q26
    """
    sql = """
        SELECT 
            c.complex_id,
            c.complex_name
        FROM complexes c
        LEFT JOIN venues v ON c.complex_id = v.complex_id
        WHERE v.venue_id IS NULL
        ORDER BY c.complex_name
        LIMIT %s;
    """
    return run_cached_query(sql, (limit,))


def get_timezone_distribution(limit: int = 15) -> pd.DataFrame:
    """Retrieve venue distribution across global timezones.
    
    Mapped to: Q11
    """
    sql = """
        SELECT 
            timezone,
            COUNT(venue_id) AS venue_count,
            COUNT(DISTINCT country_name) AS country_count
        FROM venues
        GROUP BY timezone
        ORDER BY venue_count DESC
        LIMIT %s;
    """
    return run_cached_query(sql, (limit,))


def search_venues(
    country: Optional[str] = None,
    city: Optional[str] = None,
    search_query: Optional[str] = None,
    limit: int = 100,
) -> pd.DataFrame:
    """Search venues with dynamic filtering by country, city, or complex.
    
    Mapped to: Q08, Q10, Q14 (Parameterized)
    """
    conditions = ["1=1"]
    params: List[Any] = []

    if country and country != "All":
        conditions.append("v.country_name = %s")
        params.append(country)
    if city and city != "All":
        conditions.append("v.city_name = %s")
        params.append(city)
    if search_query and search_query.strip():
        conditions.append("(v.venue_name ILIKE %s OR comp.complex_name ILIKE %s OR v.venue_id ILIKE %s)")
        term = f"%{search_query.strip()}%"
        params.extend([term, term, term])

    params.append(limit)
    where_clause = " WHERE " + " AND ".join(conditions)
    sql = f"""
        SELECT 
            v.venue_id,
            v.venue_name,
            comp.complex_name,
            v.city_name,
            v.country_name,
            v.country_code,
            v.timezone
        FROM venues v
        JOIN complexes comp ON v.complex_id = comp.complex_id
        {where_clause}
        ORDER BY comp.complex_name, v.venue_name
        LIMIT %s;
    """
    return run_cached_query(sql, tuple(params))


# =============================================================================
# 4. PLAYER & DEMOGRAPHIC ANALYTICS QUERIES (Mapped to Q15, Q18, Q19, Q27, Q28)
# =============================================================================

def get_player_demographics_kpis() -> Dict[str, Any]:
    """Retrieve player demographic KPIs.
    
    Mapped to: Q27
    """
    sql = """
        SELECT 
            COUNT(DISTINCT c.competitor_id) AS total_ranked_players,
            COUNT(DISTINCT c.competitor_id) FILTER (WHERE r.tour = 'ATP') AS atp_players,
            COUNT(DISTINCT c.competitor_id) FILTER (WHERE r.tour = 'WTA') AS wta_players,
            COUNT(DISTINCT c.country) FILTER (WHERE c.country <> 'Neutral') AS distinct_countries,
            COUNT(*) FILTER (WHERE c.country = 'Neutral') AS neutral_players,
            COUNT(*) FILTER (WHERE c.country_code IS NULL) AS null_country_code_players
        FROM competitors c
        JOIN competitor_rankings r ON c.competitor_id = r.competitor_id;
    """
    df = run_cached_query(sql)
    return df.iloc[0].to_dict() if not df.empty else {}


def get_neutral_competitors_summary() -> pd.DataFrame:
    """Analyze Neutral athlete counts, rank ranges, and points by tour.
    
    Mapped to: Q28
    """
    sql = """
        SELECT 
            r.tour,
            COUNT(*) AS neutral_player_count,
            MIN(r.rank) AS highest_rank,
            MAX(r.rank) AS lowest_rank,
            ROUND(AVG(r.rank), 1) AS avg_rank,
            SUM(r.points) AS total_points,
            ROUND(AVG(r.points), 1) AS avg_points
        FROM competitors c
        JOIN competitor_rankings r ON c.competitor_id = r.competitor_id
        WHERE c.country = 'Neutral'
        GROUP BY r.tour
        ORDER BY r.tour;
    """
    return run_cached_query(sql)


def get_top_countries_by_players(limit: int = 15) -> pd.DataFrame:
    """Retrieve top nations ranked by doubles player count and points.
    
    Mapped to: Q19
    """
    sql = """
        SELECT 
            c.country,
            COALESCE(c.country_code, 'NEU') AS country_code,
            COUNT(DISTINCT c.competitor_id) AS competitor_count,
            SUM(r.points) AS aggregate_points,
            ROUND(AVG(r.points), 1) AS avg_points_per_player
        FROM competitors c
        JOIN competitor_rankings r ON c.competitor_id = r.competitor_id
        GROUP BY c.country, c.country_code
        ORDER BY competitor_count DESC, aggregate_points DESC
        LIMIT %s;
    """
    return run_cached_query(sql, (limit,))


def get_country_performance_stats(country: str = "Croatia") -> Dict[str, Any]:
    """Calculate aggregate points and metrics for a specific nation.
    
    Mapped to: Q18 (Parameterized)
    """
    sql = """
        SELECT 
            c.country,
            COUNT(DISTINCT c.competitor_id) AS competitor_count,
            COALESCE(SUM(r.points), 0) AS total_points,
            ROUND(AVG(r.points), 2) AS average_points,
            MIN(r.rank) AS top_rank
        FROM competitors c
        JOIN competitor_rankings r ON c.competitor_id = r.competitor_id
        WHERE c.country ILIKE %s OR c.country_code ILIKE %s
        GROUP BY c.country;
    """
    df = run_cached_query(sql, (country, country))
    return df.iloc[0].to_dict() if not df.empty else {}


def get_competitor_details(competitor_id: str, tour: str) -> Dict[str, Any]:
    """Retrieve the selected competitor's profile and current ranking snapshot."""
    sql = """
        SELECT
            c.competitor_id,
            c.name AS player_name,
            c.country,
            COALESCE(c.country_code, 'NEU') AS country_code,
            r.tour,
            r.gender,
            r.rank,
            r.movement,
            r.points,
            r.competitions_played,
            r.year,
            r.week
        FROM competitors c
        JOIN competitor_rankings r ON r.competitor_id = c.competitor_id
        WHERE c.competitor_id = %s AND r.tour = %s
        ORDER BY r.year DESC, r.week DESC
        LIMIT 1;
    """
    df = run_cached_query(sql, (competitor_id, tour))
    return df.iloc[0].to_dict() if not df.empty else {}


def search_players(
    tour: Optional[str] = None,
    country: Optional[str] = None,
    rank_min: int = 1,
    rank_max: int = 500,
    points_min: int = 0,
    search_query: Optional[str] = None,
    limit: int = 100,
) -> pd.DataFrame:
    """Filter and search doubles players roster with NULL country code handling.
    
    Mapped to: Q15 (Parameterized)
    """
    conditions = ["r.rank BETWEEN %s AND %s", "r.points >= %s"]
    params: List[Any] = [rank_min, rank_max, max(0, int(points_min))]

    if tour and tour != "All":
        conditions.append("r.tour = %s")
        params.append(tour)
    if country and country != "All":
        conditions.append("c.country = %s")
        params.append(country)
    if search_query and search_query.strip():
        conditions.append("(c.name ILIKE %s OR c.abbreviation ILIKE %s OR c.competitor_id ILIKE %s)")
        term = f"%{search_query.strip()}%"
        params.extend([term, term, term])

    params.append(limit)
    where_clause = " WHERE " + " AND ".join(conditions)
    sql = f"""
        SELECT 
            c.competitor_id,
            r.rank,
            r.tour,
            c.name AS player_name,
            c.country,
            COALESCE(c.country_code, 'NEU') AS country_code,
            c.abbreviation,
            r.points,
            r.movement,
            r.competitions_played
        FROM competitor_rankings r
        JOIN competitors c ON r.competitor_id = c.competitor_id
        {where_clause}
        ORDER BY r.tour, r.rank ASC, c.name ASC
        LIMIT %s;
    """
    return run_cached_query(sql, tuple(params))


# =============================================================================
# 5. RANKING & LEADERBOARD ANALYTICS QUERIES (Mapped to Q16, Q17, Q20, Q29 - Q32)
# =============================================================================

def get_doubles_leaderboard(tour: str = "ATP", top_n: int = 10) -> pd.DataFrame:
    """Retrieve official doubles leaderboard preserving ties.
    
    Mapped to: Q29 (ATP) and Q30 (WTA)
    """
    sql = """
        SELECT 
            r.rank,
            c.name AS player_name,
            c.country,
            COALESCE(c.country_code, 'NEU') AS country_code,
            c.abbreviation,
            r.points,
            r.movement,
            r.competitions_played,
            r.year,
            r.week
        FROM competitor_rankings r
        JOIN competitors c ON r.competitor_id = c.competitor_id
        WHERE r.tour = %s AND r.rank <= %s
        ORDER BY r.rank ASC, r.points DESC, c.name ASC;
    """
    return run_cached_query(sql, (tour, top_n))


def get_snapshot_leaders() -> pd.DataFrame:
    """Identify competitors with highest points in current ranking snapshot.
    
    Mapped to: Q20
    """
    sql = """
        SELECT 
            r.tour,
            r.rank,
            c.name AS competitor_name,
            c.country,
            r.points,
            r.year,
            r.week
        FROM competitor_rankings r
        JOIN competitors c ON r.competitor_id = c.competitor_id
        WHERE r.points = (
            SELECT MAX(points) 
            FROM competitor_rankings r2 
            WHERE r2.tour = r.tour
        )
        ORDER BY r.tour, c.name;
    """
    return run_cached_query(sql)


def get_rankings_tour_statistics() -> pd.DataFrame:
    """Calculate comparative statistical metrics between ATP and WTA tours.
    
    Mapped to: Q31
    """
    sql = """
        SELECT 
            tour,
            COUNT(*) AS player_count,
            SUM(points) AS total_points,
            ROUND(AVG(points), 1) AS mean_points,
            ROUND(STDDEV(points), 1) AS stddev_points,
            MIN(points) AS min_points,
            PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY points) AS median_points,
            MAX(points) AS max_points,
            ROUND(AVG(competitions_played), 1) AS avg_competitions_played
        FROM competitor_rankings
        GROUP BY tour
        ORDER BY tour;
    """
    return run_cached_query(sql)


def get_ranking_movement_summary() -> pd.DataFrame:
    """Aggregate ranking movement patterns: Steady (0), Climbers (>0), Droppers (<0).
    
    Mapped to: Q17
    """
    sql = """
        SELECT 
            tour,
            CASE 
                WHEN movement > 0 THEN 'Climbed (Up)'
                WHEN movement < 0 THEN 'Dropped (Down)'
                ELSE 'Steady (No Movement)'
            END AS movement_category,
            COUNT(*) AS player_count,
            ROUND(COUNT(*)::numeric * 100.0 / 500, 1) AS pct_of_tour
        FROM competitor_rankings
        GROUP BY 
            tour,
            CASE 
                WHEN movement > 0 THEN 'Climbed (Up)'
                WHEN movement < 0 THEN 'Dropped (Down)'
                ELSE 'Steady (No Movement)'
            END
        ORDER BY tour, player_count DESC;
    """
    return run_cached_query(sql)


def get_ranking_ties(max_rank: int = 50) -> pd.DataFrame:
    """Detect and quantify competitive ranking ties where players share identical ranks.
    
    Mapped to: Q32, Q16
    """
    sql = """
        SELECT 
            r.tour,
            r.rank,
            r.points,
            COUNT(*) AS tied_competitors,
            STRING_AGG(c.name, '; ' ORDER BY c.name) AS tied_players
        FROM competitor_rankings r
        JOIN competitors c ON r.competitor_id = c.competitor_id
        WHERE r.rank <= %s
        GROUP BY r.tour, r.rank, r.points
        HAVING COUNT(*) > 1
        ORDER BY r.tour, r.rank;
    """
    return run_cached_query(sql, (max_rank,))


# =============================================================================
# 6. FILTER OPTIONS HELPER QUERIES
# =============================================================================

def get_filter_categories() -> List[str]:
    """Retrieve distinct category names for select dropdowns."""
    df = run_cached_query("SELECT category_name FROM categories ORDER BY category_name;")
    return ["All"] + df["category_name"].tolist() if not df.empty else ["All"]


def get_filter_countries() -> List[str]:
    """Retrieve distinct player country names for select dropdowns."""
    df = run_cached_query("SELECT DISTINCT country FROM competitors ORDER BY country;")
    return ["All"] + df["country"].tolist() if not df.empty else ["All"]


def get_filter_venue_countries() -> List[str]:
    """Retrieve distinct venue country names for select dropdowns."""
    df = run_cached_query("SELECT DISTINCT country_name FROM venues ORDER BY country_name;")
    return ["All"] + df["country_name"].tolist() if not df.empty else ["All"]


# =============================================================================
# 7. ADVANCED VISUALIZATION QUERIES
# =============================================================================

def get_country_tour_representation(limit: int = 15) -> pd.DataFrame:
    """Retrieve national representation broken down into ATP vs WTA for dumbbell analysis.
    
    Mapped to: Q18, Q19, Q27
    """
    sql = """
        SELECT 
            COALESCE(c.country, 'Neutral') AS country,
            c.country_code,
            COUNT(CASE WHEN r.tour = 'ATP' THEN 1 END) AS atp_count,
            COUNT(CASE WHEN r.tour = 'WTA' THEN 1 END) AS wta_count,
            COUNT(*) AS total_count,
            SUM(r.points) AS total_points
        FROM competitors c
        JOIN competitor_rankings r ON c.competitor_id = r.competitor_id
        GROUP BY COALESCE(c.country, 'Neutral'), c.country_code
        ORDER BY total_count DESC
        LIMIT %s;
    """
    return run_cached_query(sql, (limit,))


def get_all_ranking_points() -> pd.DataFrame:
    """Retrieve all player ranking points with tour classification for histogram/distribution.
    
    Mapped to: Q31, Q27
    """
    sql = """
        SELECT 
            r.competitor_id,
            c.name AS player_name,
            c.country,
            r.tour,
            r.rank,
            r.points,
            r.movement,
            r.competitions_played
        FROM competitor_rankings r
        JOIN competitors c ON r.competitor_id = c.competitor_id
        WHERE r.points IS NOT NULL
        ORDER BY r.points DESC;
    """
    return run_cached_query(sql)


def get_competition_full_hierarchy_tree() -> pd.DataFrame:
    """Retrieve competition tree data across category, format, and gender for sunburst visualizers.
    
    Mapped to: Q06, Q22
    """
    sql = """
        SELECT 
            cat.category_name,
            c.type AS format,
            c.gender,
            COUNT(*) AS count
        FROM competitions c
        JOIN categories cat ON c.category_id = cat.category_id
        GROUP BY cat.category_name, c.type, c.gender
        ORDER BY count DESC;
    """
    return run_cached_query(sql)
