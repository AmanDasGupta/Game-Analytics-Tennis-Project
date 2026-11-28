"""Tests for Phase 3 SQL Analytics.

Verifies that all 32 analytical queries execute without errors,
return consistent row counts, and uphold business invariants.
"""

from __future__ import annotations

import pytest

from src.database.connection import get_db_connection
from src.database.queries import run_query
from scripts.audit_phase3_analytics import QUERIES


class TestAnalyticalQueriesExecution:
    """Test suite ensuring all 32 analytical queries execute cleanly against PostgreSQL."""

    @pytest.mark.parametrize("qid,title,desc,sql", QUERIES)
    def test_query_execution_and_validity(self, qid: str, title: str, desc: str, sql: str) -> None:
        """Every analytical query must execute cleanly and return a valid DataFrame."""
        df = run_query(sql)
        assert df is not None
        assert not df.empty, f"Query [{qid}] returned an empty result set unexpectedly."

    def test_competition_kpis(self) -> None:
        """Q21 KPI audit must match known total competitions and root breakdown."""
        df = run_query("""
            SELECT 
                COUNT(*) AS total_competitions,
                COUNT(DISTINCT category_id) AS total_categories,
                COUNT(*) FILTER (WHERE parent_id IS NULL) AS root_competitions
            FROM competitions;
        """)
        assert df.iloc[0]["total_competitions"] == 6743
        assert df.iloc[0]["total_categories"] == 18
        assert df.iloc[0]["root_competitions"] == 647

    def test_venue_capacity_metrics(self) -> None:
        """Q25 court capacity statistics must reconcile with total venues and complexes."""
        df = run_query("""
            WITH ComplexStats AS (
                SELECT c.complex_id, COUNT(v.venue_id) AS court_count
                FROM complexes c
                LEFT JOIN venues v ON c.complex_id = v.complex_id
                GROUP BY c.complex_id
            )
            SELECT 
                COUNT(*) AS total_complexes,
                SUM(court_count) AS total_venues,
                COUNT(*) FILTER (WHERE court_count = 0) AS complexes_with_zero_venues
            FROM ComplexStats;
        """)
        assert df.iloc[0]["total_complexes"] == 789
        assert df.iloc[0]["total_venues"] == 4196
        assert df.iloc[0]["complexes_with_zero_venues"] == 161

    def test_ranking_tour_parity(self) -> None:
        """Q31 statistical comparison must verify equal 500-player representation across tours."""
        df = run_query("""
            SELECT tour, COUNT(*) AS player_count, SUM(points) AS total_points
            FROM competitor_rankings
            GROUP BY tour
            ORDER BY tour;
        """)
        assert len(df) == 2
        assert df.iloc[0]["player_count"] == 500  # ATP
        assert df.iloc[1]["player_count"] == 500  # WTA
        assert df.iloc[0]["total_points"] > 0
        assert df.iloc[1]["total_points"] > 0
