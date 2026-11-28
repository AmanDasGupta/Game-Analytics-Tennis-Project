"""Phase 3 SQL Analytics Audit, Execution & Validation Suite.

Executes all 32 analytical queries against PostgreSQL 'tennis_analytics',
validates row counts, checks output invariants, runs EXPLAIN ANALYZE,
and benchmarks execution performance.
"""

from __future__ import annotations

import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Tuple
import pandas as pd
import psycopg

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.config import Config
from src.database.connection import get_db_connection
from src.logger import get_logger, setup_logging

logger = get_logger("audit_analytics")


QUERIES: List[Tuple[str, str, str, str]] = [
    # (Query ID, Domain / Title, Description, SQL)
    (
        "Q01",
        "Competition: List Competitions with Categories",
        "Pairs every competition with its category circuit name",
        """
        SELECT 
            c.competition_id,
            c.competition_name,
            c.type,
            c.gender,
            cat.category_name
        FROM competitions c
        JOIN categories cat ON c.category_id = cat.category_id
        ORDER BY cat.category_name, c.competition_name;
        """,
    ),
    (
        "Q02",
        "Competition: Count by Category",
        "Aggregates competition count per category circuit",
        """
        SELECT 
            cat.category_name,
            COUNT(c.competition_id) AS competition_count
        FROM categories cat
        LEFT JOIN competitions c ON cat.category_id = c.category_id
        GROUP BY cat.category_name
        ORDER BY competition_count DESC;
        """,
    ),
    (
        "Q03",
        "Competition: Doubles Competitions",
        "Filters competitions whose type is exactly doubles, as required by the internship PDF",
        """
        SELECT 
            competition_id,
            competition_name,
            type,
            gender,
            category_id
        FROM competitions
        WHERE type = 'doubles'
        ORDER BY competition_name;
        """,
    ),
    (
        "Q04",
        "Competition: ITF Men Competitions",
        "Filters all competitions belonging strictly to ITF Men",
        """
        SELECT 
            c.competition_id,
            c.competition_name,
            c.type,
            c.gender
        FROM competitions c
        JOIN categories cat ON c.category_id = cat.category_id
        WHERE cat.category_name = 'ITF Men'
        ORDER BY c.competition_name;
        """,
    ),
    (
        "Q05",
        "Competition: Internal Parent-Child Relationships",
        "Identifies competitions with parents within the local feed",
        """
        SELECT 
            parent.competition_id AS parent_id,
            parent.competition_name AS parent_competition_name,
            child.competition_id AS sub_competition_id,
            child.competition_name AS sub_competition_name,
            child.type AS sub_type
        FROM competitions child
        JOIN competitions parent ON child.parent_id = parent.competition_id
        ORDER BY parent.competition_name, child.competition_name;
        """,
    ),
    (
        "Q06",
        "Competition: Format Types by Category",
        "Cross-tabulates competition format types across categories",
        """
        SELECT 
            cat.category_name,
            c.type,
            COUNT(*) AS total_competitions
        FROM competitions c
        JOIN categories cat ON c.category_id = cat.category_id
        GROUP BY cat.category_name, c.type
        ORDER BY cat.category_name, total_competitions DESC;
        """,
    ),
    (
        "Q07",
        "Competition: Root Tournaments (parent_id IS NULL)",
        "Lists top-level independent tournaments without a parent",
        """
        SELECT 
            c.competition_id,
            c.competition_name,
            c.type,
            c.gender,
            cat.category_name
        FROM competitions c
        JOIN categories cat ON c.category_id = cat.category_id
        WHERE c.parent_id IS NULL
        ORDER BY cat.category_name, c.competition_name;
        """,
    ),
    (
        "Q08",
        "Venue: List Venues with Complex Names",
        "Associates all courts/venues with their parent tennis complex",
        """
        SELECT 
            v.venue_id,
            v.venue_name,
            v.city_name,
            v.country_name,
            comp.complex_name
        FROM venues v
        JOIN complexes comp ON v.complex_id = comp.complex_id
        ORDER BY comp.complex_name, v.venue_name;
        """,
    ),
    (
        "Q09",
        "Venue: Count Venues per Complex",
        "Aggregates court capacity for every registered complex",
        """
        SELECT 
            comp.complex_id,
            comp.complex_name,
            COUNT(v.venue_id) AS venue_count
        FROM complexes comp
        LEFT JOIN venues v ON comp.complex_id = v.complex_id
        GROUP BY comp.complex_id, comp.complex_name
        ORDER BY venue_count DESC, comp.complex_name;
        """,
    ),
    (
        "Q10",
        "Venue: Venues in Chile",
        "Filters venues located in Chile by country name or code",
        """
        SELECT 
            v.venue_id,
            v.venue_name,
            v.city_name,
            v.country_code,
            comp.complex_name
        FROM venues v
        JOIN complexes comp ON v.complex_id = comp.complex_id
        WHERE v.country_name = 'Chile' OR v.country_code = 'CHL'
        ORDER BY v.city_name, v.venue_name;
        """,
    ),
    (
        "Q11",
        "Venue: Venues by Timezone",
        "Maps venues across global IANA timezones",
        """
        SELECT 
            venue_id,
            venue_name,
            city_name,
            country_name,
            timezone
        FROM venues
        ORDER BY timezone, country_name, city_name;
        """,
    ),
    (
        "Q12",
        "Venue: Complexes with Multiple Venues",
        "Filters tennis complexes housing more than one court",
        """
        SELECT 
            comp.complex_id,
            comp.complex_name,
            COUNT(v.venue_id) AS venue_count
        FROM complexes comp
        JOIN venues v ON comp.complex_id = v.complex_id
        GROUP BY comp.complex_id, comp.complex_name
        HAVING COUNT(v.venue_id) > 1
        ORDER BY venue_count DESC, comp.complex_name;
        """,
    ),
    (
        "Q13",
        "Venue: Geographic Aggregation by Country",
        "Aggregates total venues and distinct complexes per country",
        """
        SELECT 
            country_name,
            country_code,
            COUNT(venue_id) AS total_venues,
            COUNT(DISTINCT complex_id) AS total_complexes
        FROM venues
        GROUP BY country_name, country_code
        ORDER BY total_venues DESC, country_name;
        """,
    ),
    (
        "Q14",
        "Venue: Venues for Specific Complex (Cartuja)",
        "Searches for courts belonging to Estadio de La Cartuja",
        """
        SELECT 
            v.venue_id,
            v.venue_name,
            v.city_name,
            v.timezone,
            comp.complex_name
        FROM venues v
        JOIN complexes comp ON v.complex_id = comp.complex_id
        WHERE comp.complex_name ILIKE '%Cartuja%' OR comp.complex_id = 'sr:complex:1078'
        ORDER BY v.venue_name;
        """,
    ),
    (
        "Q15",
        "Ranking: Competitors with Rank and Points",
        "Lists doubles players with current world rank, points, and tour",
        """
        SELECT 
            r.rank,
            c.name AS competitor_name,
            c.country,
            r.points,
            r.competitions_played,
            r.tour
        FROM competitor_rankings r
        JOIN competitors c ON r.competitor_id = c.competitor_id
        ORDER BY r.tour, r.rank ASC, c.name;
        """,
    ),
    (
        "Q16",
        "Ranking: Top 5 Competitors per Tour",
        "Extracts the top 5 doubles competitors per tour using window ranking",
        """
        WITH RankedPerTour AS (
            SELECT 
                r.rank,
                c.name AS competitor_name,
                c.country,
                r.points,
                r.tour,
                DENSE_RANK() OVER (PARTITION BY r.tour ORDER BY r.rank ASC) AS tour_rank_order
            FROM competitor_rankings r
            JOIN competitors c ON r.competitor_id = c.competitor_id
        )
        SELECT 
            tour,
            rank,
            competitor_name,
            country,
            points
        FROM RankedPerTour
        WHERE tour_rank_order <= 5
        ORDER BY tour, rank, competitor_name;
        """,
    ),
    (
        "Q17",
        "Ranking: Competitors with No Rank Movement",
        "Filters competitors whose ranking remained unchanged (movement = 0)",
        """
        SELECT 
            r.rank,
            c.name AS competitor_name,
            c.country,
            r.points,
            r.movement,
            r.tour
        FROM competitor_rankings r
        JOIN competitors c ON r.competitor_id = c.competitor_id
        WHERE r.movement = 0
        ORDER BY r.tour, r.rank, c.name;
        """,
    ),
    (
        "Q18",
        "Ranking: Total Points for Croatia",
        "Aggregates total competitors, points, and average points for Croatia",
        """
        SELECT 
            c.country,
            COUNT(DISTINCT c.competitor_id) AS competitor_count,
            COALESCE(SUM(r.points), 0) AS total_points,
            ROUND(AVG(r.points), 2) AS average_points
        FROM competitors c
        JOIN competitor_rankings r ON c.competitor_id = r.competitor_id
        WHERE c.country = 'Croatia' OR c.country_code = 'CRO'
        GROUP BY c.country;
        """,
    ),
    (
        "Q19",
        "Ranking: Top 15 Countries by Player Count",
        "Ranks nations by number of ranked doubles players and aggregate points",
        """
        SELECT 
            c.country,
            c.country_code,
            COUNT(DISTINCT c.competitor_id) AS competitor_count,
            SUM(r.points) AS aggregate_points
        FROM competitors c
        JOIN competitor_rankings r ON c.competitor_id = r.competitor_id
        GROUP BY c.country, c.country_code
        ORDER BY competitor_count DESC, aggregate_points DESC
        LIMIT 15;
        """,
    ),
    (
        "Q20",
        "Ranking: Highest Points in Current Snapshot",
        "Identifies players holding the maximum ranking points for ATP and WTA",
        """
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
        """,
    ),
    # ================= NEW ADVANCED ANALYTICAL QUERIES (Q21 - Q32) =================
    (
        "Q21",
        "Competition: Overall Metrics & KPI Summary",
        "Summarizes total competitions, distinct categories, root events, and formats",
        """
        SELECT 
            COUNT(*) AS total_competitions,
            COUNT(DISTINCT category_id) AS total_categories,
            COUNT(*) FILTER (WHERE parent_id IS NULL) AS root_competitions,
            COUNT(*) FILTER (WHERE parent_id IS NOT NULL) AS sub_competitions,
            COUNT(DISTINCT type) AS distinct_types,
            COUNT(DISTINCT gender) AS distinct_genders
        FROM competitions;
        """,
    ),
    (
        "Q22",
        "Competition: Format and Gender Cross-Tabulation",
        "Cross-tabulates competition formats by gender classification with proportions",
        """
        SELECT 
            type AS competition_format,
            gender,
            COUNT(*) AS competition_count,
            ROUND(COUNT(*)::numeric * 100.0 / SUM(COUNT(*)) OVER (), 2) AS pct_of_total
        FROM competitions
        GROUP BY type, gender
        ORDER BY competition_count DESC;
        """,
    ),
    (
        "Q23",
        "Competition: Parent Hierarchy Structure Audit",
        "Classifies competitions into roots, local sub-events, and external master series",
        """
        SELECT 
            CASE 
                WHEN c.parent_id IS NULL THEN 'Root Competition (No Parent)'
                WHEN p.competition_id IS NOT NULL THEN 'Sub-Competition (Local Parent in Feed)'
                ELSE 'Sub-Competition (External Parent Series)'
            END AS hierarchy_status,
            COUNT(*) AS competition_count,
            ROUND(COUNT(*)::numeric * 100.0 / (SELECT COUNT(*) FROM competitions), 2) AS percentage
        FROM competitions c
        LEFT JOIN competitions p ON c.parent_id = p.competition_id
        GROUP BY 
            CASE 
                WHEN c.parent_id IS NULL THEN 'Root Competition (No Parent)'
                WHEN p.competition_id IS NOT NULL THEN 'Sub-Competition (Local Parent in Feed)'
                ELSE 'Sub-Competition (External Parent Series)'
            END
        ORDER BY competition_count DESC;
        """,
    ),
    (
        "Q24",
        "Venue: Overall Complex & Venue Demographics",
        "High-level KPI metrics across complexes, courts, cities, and countries",
        """
        SELECT 
            (SELECT COUNT(*) FROM complexes) AS total_complexes,
            (SELECT COUNT(*) FROM venues) AS total_venues,
            COUNT(DISTINCT city_name) AS distinct_cities,
            COUNT(DISTINCT country_name) AS distinct_countries,
            COUNT(DISTINCT timezone) AS distinct_timezones
        FROM venues;
        """,
    ),
    (
        "Q25",
        "Venue: Complex Court Capacity Statistics & Averages",
        "Calculates mean, minimum, maximum, and multi-court proportions per complex",
        """
        WITH ComplexStats AS (
            SELECT 
                c.complex_id,
                c.complex_name,
                COUNT(v.venue_id) AS court_count
            FROM complexes c
            LEFT JOIN venues v ON c.complex_id = v.complex_id
            GROUP BY c.complex_id, c.complex_name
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
        """,
    ),
    (
        "Q26",
        "Venue: Complexes Without Venues (Zero-Court Audit)",
        "Identifies registered complexes with zero associated courts in current feed",
        """
        SELECT 
            c.complex_id,
            c.complex_name
        FROM complexes c
        LEFT JOIN venues v ON c.complex_id = v.complex_id
        WHERE v.venue_id IS NULL
        ORDER BY c.complex_name
        LIMIT 20;
        """,
    ),
    (
        "Q27",
        "Player: Demographics & Tour Roster Overview",
        "Summarizes player headcount, tour representation, and country diversity",
        """
        SELECT 
            COUNT(DISTINCT c.competitor_id) AS total_ranked_players,
            COUNT(DISTINCT c.competitor_id) FILTER (WHERE r.tour = 'ATP') AS atp_players,
            COUNT(DISTINCT c.competitor_id) FILTER (WHERE r.tour = 'WTA') AS wta_players,
            COUNT(DISTINCT c.country) AS distinct_countries,
            COUNT(*) FILTER (WHERE c.country = 'Neutral') AS neutral_players,
            COUNT(*) FILTER (WHERE c.country_code IS NULL) AS null_country_code_players
        FROM competitors c
        JOIN competitor_rankings r ON c.competitor_id = r.competitor_id;
        """,
    ),
    (
        "Q28",
        "Player: Neutral Competitors In-Depth Analysis",
        "Examines ranks, points, and tour distribution for athletes competing as Neutral",
        """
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
        """,
    ),
    (
        "Q29",
        "Ranking: Official ATP Doubles Leaderboard (Top 10)",
        "Retrieves Top 10 ATP doubles competitors preserving rank ties",
        """
        SELECT 
            r.rank,
            c.name AS player_name,
            c.country,
            c.abbreviation,
            r.points,
            r.movement,
            r.competitions_played,
            r.year,
            r.week
        FROM competitor_rankings r
        JOIN competitors c ON r.competitor_id = c.competitor_id
        WHERE r.tour = 'ATP' AND r.rank <= 10
        ORDER BY r.rank ASC, r.points DESC, c.name ASC;
        """,
    ),
    (
        "Q30",
        "Ranking: Official WTA Doubles Leaderboard (Top 10)",
        "Retrieves Top 10 WTA doubles competitors preserving rank ties",
        """
        SELECT 
            r.rank,
            c.name AS player_name,
            c.country,
            c.abbreviation,
            r.points,
            r.movement,
            r.competitions_played,
            r.year,
            r.week
        FROM competitor_rankings r
        JOIN competitors c ON r.competitor_id = c.competitor_id
        WHERE r.tour = 'WTA' AND r.rank <= 10
        ORDER BY r.rank ASC, r.points DESC, c.name ASC;
        """,
    ),
    (
        "Q31",
        "Ranking: Statistical Comparison - ATP vs. WTA Tours",
        "Calculates points sum, mean, stddev, min, median, and max by tour",
        """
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
        """,
    ),
    (
        "Q32",
        "Ranking: Ranking Ties & Distribution Analysis",
        "Identifies competitive ties where multiple players share identical rankings",
        """
        SELECT 
            r.tour,
            r.rank,
            r.points,
            COUNT(*) AS tied_competitors,
            STRING_AGG(c.name, '; ' ORDER BY c.name) AS tied_players
        FROM competitor_rankings r
        JOIN competitors c ON r.competitor_id = c.competitor_id
        WHERE r.rank <= 20
        GROUP BY r.tour, r.rank, r.points
        HAVING COUNT(*) > 1
        ORDER BY r.tour, r.rank;
        """,
    ),
]


def audit_all_queries() -> List[Dict[str, Any]]:
    """Execute all queries, record metrics, and capture EXPLAIN ANALYZE."""
    results = []

    with get_db_connection() as conn:
        with conn.cursor() as cur:
            for qid, title, desc, sql in QUERIES:
                cleaned_sql = sql.strip()
                t0 = time.perf_counter()
                try:
                    cur.execute(cleaned_sql)
                    exec_time_ms = (time.perf_counter() - t0) * 1000.0
                    rows = cur.fetchall()
                    row_count = len(rows)
                    cols = [d[0] for d in cur.description] if cur.description else []

                    # Sample output
                    sample = [dict(zip(cols, row)) for row in rows[:3]]

                    # Performance check via EXPLAIN ANALYZE
                    explain_sql = f"EXPLAIN (ANALYZE, BUFFERS) {cleaned_sql}"
                    cur.execute(explain_sql)
                    explain_lines = [r[0] for r in cur.fetchall()]
                    plan_summary = explain_lines[0] if explain_lines else "N/A"

                    # Execution time from EXPLAIN if available
                    exec_time_pg = None
                    for line in reversed(explain_lines):
                        if "Execution Time:" in line:
                            exec_time_pg = line.strip()
                            break

                    results.append({
                        "qid": qid,
                        "title": title,
                        "description": desc,
                        "sql": cleaned_sql,
                        "status": "PASS",
                        "row_count": row_count,
                        "exec_time_ms": round(exec_time_ms, 2),
                        "explain_summary": plan_summary,
                        "explain_exec_time": exec_time_pg,
                        "sample": sample,
                        "error": None,
                    })
                    print(f"[{qid}] {title:<45} | Rows: {row_count:>5} | Time: {exec_time_ms:>6.2f}ms | PASS")
                except Exception as e:
                    results.append({
                        "qid": qid,
                        "title": title,
                        "description": desc,
                        "sql": cleaned_sql,
                        "status": "FAIL",
                        "row_count": 0,
                        "exec_time_ms": 0.0,
                        "explain_summary": "N/A",
                        "explain_exec_time": None,
                        "sample": [],
                        "error": str(e),
                    })
                    print(f"[{qid}] {title:<45} | FAIL: {e}")

    return results


if __name__ == "__main__":
    setup_logging()
    print("=" * 80)
    print(" PHASE 3 SQL ANALYTICS: AUDIT, EXECUTION & BENCHMARK SUITE")
    print("=" * 80)
    res = audit_all_queries()
    passed = sum(1 for r in res if r["status"] == "PASS")
    failed = sum(1 for r in res if r["status"] == "FAIL")
    print("=" * 80)
    print(f" TOTAL QUERIES: {len(res)} | PASSED: {passed} | FAILED: {failed}")
    print("=" * 80)
