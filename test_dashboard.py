"""Comprehensive tests for Streamlit Tennis Analytics Dashboard (Phase 4).

Validates:
- Database connectivity checks and cached query execution
- All 21 analytical query wrapper functions (mapped to Q01–Q32)
- Query filtering, parameter binding, and edge-case handling
- Plotly chart builders and theme configuration
- Dashboard utility formatting functions
"""

from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
import pytest

from dashboard.charts.competition_charts import (
    build_category_bar_chart,
    build_format_donut_chart,
    build_gender_format_grouped_bar,
    build_hierarchy_donut_chart,
)
from dashboard.charts.player_charts import (
    build_neutral_athletes_bar,
    build_players_by_country_bar,
    build_tour_parity_donut,
)
from dashboard.charts.ranking_charts import (
    build_leaderboard_bar,
    build_movement_donut_chart,
    build_tour_points_comparison_bar,
)
from dashboard.charts.venue_charts import (
    build_timezone_bar_chart,
    build_top_complexes_bar,
    build_venues_by_country_bar,
)
from dashboard.database import check_database_status, run_cached_query, run_query
from dashboard.queries import (
    get_competition_format_distribution,
    get_competition_hierarchy_audit,
    get_competitor_details,
    get_competitions_by_category,
    get_complex_capacity_stats,
    get_country_performance_stats,
    get_doubles_competition_stats,
    get_doubles_leaderboard,
    get_executive_kpis,
    get_filter_categories,
    get_filter_countries,
    get_filter_venue_countries,
    get_format_gender_cross_tab,
    get_neutral_competitors_summary,
    get_player_demographics_kpis,
    get_ranking_movement_summary,
    get_ranking_ties,
    get_rankings_tour_statistics,
    get_root_competitions,
    get_snapshot_leaders,
    get_timezone_distribution,
    get_top_complexes_by_courts,
    get_top_countries_by_players,
    get_venue_demographics_kpis,
    get_venues_by_country,
    get_zero_court_complexes,
    search_competitions,
    search_players,
    search_venues,
)
from dashboard.utils import (
    format_country_code,
    format_country_name,
    format_movement,
    format_number,
    format_percentage,
)


class TestDashboardDatabase:
    """Test dashboard database layer and connectivity."""

    def test_database_connectivity(self) -> None:
        """Verify PostgreSQL connectivity returns accessible=True."""
        status = check_database_status()
        assert status["accessible"] is True
        assert status["target_db"] in ("tennis_analytics", "postgres")
        assert status["version"] is not None

    def test_run_cached_query_execution(self) -> None:
        """Verify safe cached query execution against PostgreSQL."""
        df = run_cached_query("SELECT count(*) as cnt FROM categories;")
        assert isinstance(df, pd.DataFrame)
        assert len(df) == 1
        assert df["cnt"].iloc[0] == 18

    def test_run_query_parameterized(self) -> None:
        """Verify parameterized queries prevent SQL injection."""
        df = run_query("SELECT category_name FROM categories WHERE category_name = %s;", ("ATP",))
        assert isinstance(df, pd.DataFrame)
        assert len(df) == 1
        assert df["category_name"].iloc[0] == "ATP"


class TestDashboardQueries:
    """Test all 21 analytical query wrapper functions mapped to Q01-Q32."""

    def test_executive_kpis(self) -> None:
        """Mapped to Q21, Q24, Q27."""
        kpis = get_executive_kpis()
        assert isinstance(kpis, dict)
        assert kpis["total_competitions"] == 6743
        assert kpis["total_categories"] == 18
        assert kpis["total_complexes"] == 789
        assert kpis["total_venues"] == 4196
        assert kpis["total_players"] == 1000
        assert kpis["total_player_countries"] == 71
        assert kpis["highest_ranking_points"] == 11960
        assert "Siniakova" in kpis["highest_point_competitors"]
        assert kpis["atp_players"] == 500
        assert kpis["wta_players"] == 500
        assert kpis["neutral_players"] == 48

    def test_competition_queries(self) -> None:
        """Mapped to Q02, Q06, Q22, Q03, Q23, Q07."""
        # Q02
        df_cat = get_competitions_by_category()
        assert not df_cat.empty
        assert "category_name" in df_cat.columns
        assert "competition_count" in df_cat.columns
        assert df_cat["competition_count"].sum() == 6743

        # Q06
        df_fmt_cat = get_competition_format_distribution()
        assert not df_fmt_cat.empty
        assert "competition_type" in df_fmt_cat.columns

        # Q22
        df_cross = get_format_gender_cross_tab()
        assert not df_cross.empty
        assert "pct_of_total" in df_cross.columns

        # Q03
        stats = get_doubles_competition_stats()
        assert stats["total_competitions"] == 6743
        assert stats["doubles_count"] == 3056
        assert stats["mixed_doubles_count"] == 12
        assert stats["mixed_competition_count"] == 6
        assert stats["singles_count"] == 3669
        assert float(stats["doubles_percentage"]) == 45.4

        # Q23
        df_hier = get_competition_hierarchy_audit()
        assert len(df_hier) == 3
        root_row = df_hier[df_hier["hierarchy_status"].str.contains("Root")]
        external_row = df_hier[df_hier["hierarchy_status"].str.contains("External")]
        local_row = df_hier[df_hier["hierarchy_status"].str.contains("Local Parent")]
        assert root_row["competition_count"].iloc[0] == 647
        assert external_row["competition_count"].iloc[0] == 6095
        assert local_row["competition_count"].iloc[0] == 1

        # Q07
        df_roots = get_root_competitions(category="ATP", gender="men")
        assert not df_roots.empty
        assert (df_roots["gender"] == "men").all()

        # Search competitions
        df_search = search_competitions(search_query="Cup", limit=10)
        assert not df_search.empty
        assert any("Cup" in name for name in df_search["competition_name"])

    def test_venue_queries(self) -> None:
        """Mapped to Q08–Q14, Q24–Q26."""
        # Q24
        demo = get_venue_demographics_kpis()
        assert demo["total_complexes"] == 789
        assert demo["total_venues"] == 4196
        assert demo["distinct_countries"] == 79

        # Q25
        cap = get_complex_capacity_stats()
        assert cap["total_complexes"] == 789
        assert cap["total_venues"] == 4196
        assert cap["complexes_with_zero_venues"] == 161
        assert float(cap["avg_venues_per_complex"]) == 5.32

        # Q13
        df_country = get_venues_by_country(limit=10)
        assert not df_country.empty
        assert "total_venues" in df_country.columns
        assert df_country.iloc[0]["country_name"] == "USA"

        # Q09, Q12
        df_top = get_top_complexes_by_courts(limit=5)
        assert not df_top.empty
        # Buenos Aires Lawn Tennis Club is largest with 29 courts
        assert df_top.iloc[0]["court_count"] == 29

        # Q26
        df_zero = get_zero_court_complexes(limit=200)
        assert len(df_zero) == 161

        # Q11
        df_tz = get_timezone_distribution(limit=10)
        assert not df_tz.empty
        assert "timezone" in df_tz.columns

        # Search venues
        df_v_search = search_venues(country="France", limit=10)
        assert not df_v_search.empty
        assert (df_v_search["country_name"] == "France").all()

    def test_player_and_demographic_queries(self) -> None:
        """Mapped to Q15, Q18, Q19, Q27, Q28."""
        # Q27
        demo = get_player_demographics_kpis()
        assert demo["total_ranked_players"] == 1000
        assert demo["atp_players"] == 500
        assert demo["wta_players"] == 500
        assert demo["neutral_players"] == 48
        assert demo["distinct_countries"] == 71

        # Q28
        df_neutral = get_neutral_competitors_summary()
        assert len(df_neutral) == 2
        assert set(df_neutral["tour"]) == {"ATP", "WTA"}
        assert df_neutral["neutral_player_count"].sum() == 48

        # Q19
        df_top_nations = get_top_countries_by_players(limit=10)
        assert not df_top_nations.empty
        assert df_top_nations.iloc[0]["country"] == "USA"
        assert df_top_nations.iloc[0]["competitor_count"] == 112

        # Q18
        croatia = get_country_performance_stats("Croatia")
        assert croatia["country"] == "Croatia"
        assert croatia["competitor_count"] > 0
        assert croatia["total_points"] > 0

        # Q15
        df_players = search_players(tour="ATP", rank_min=1, rank_max=10, limit=20)
        assert not df_players.empty
        assert (df_players["tour"] == "ATP").all()
        assert (df_players["rank"] <= 10).all()

        # PDF feature: minimum points threshold must be applied in SQL.
        df_points = search_players(points_min=5000, limit=250)
        assert not df_points.empty
        assert (df_points["points"] >= 5000).all()

        # PDF feature: selected competitor detail viewer.
        first = df_players.iloc[0]
        detail = get_competitor_details(first["competitor_id"], first["tour"])
        assert detail["competitor_id"] == first["competitor_id"]
        assert detail["player_name"]
        assert int(detail["rank"]) >= 1

    def test_ranking_and_leaderboard_queries(self) -> None:
        """Mapped to Q16, Q17, Q20, Q29–Q32."""
        # Q29 & Q30
        df_atp = get_doubles_leaderboard("ATP", top_n=10)
        df_wta = get_doubles_leaderboard("WTA", top_n=10)
        assert len(df_atp) >= 10
        assert len(df_wta) >= 10
        assert df_atp.iloc[0]["rank"] == 1
        assert df_wta.iloc[0]["rank"] == 1

        # Q20
        df_leaders = get_snapshot_leaders()
        assert len(df_leaders) >= 2
        atp_leader = df_leaders[df_leaders["tour"] == "ATP"]
        wta_leader = df_leaders[df_leaders["tour"] == "WTA"]
        assert atp_leader["points"].iloc[0] == 8330
        assert wta_leader["points"].iloc[0] == 11960

        # Q31
        df_stats = get_rankings_tour_statistics()
        assert len(df_stats) == 2
        assert set(df_stats["tour"]) == {"ATP", "WTA"}
        assert (df_stats["player_count"] == 500).all()

        # Q17
        df_mov = get_ranking_movement_summary()
        assert not df_mov.empty
        assert "movement_category" in df_mov.columns

        # Q32 & Q16: Ranking ties preservation
        df_ties = get_ranking_ties(max_rank=10)
        assert not df_ties.empty
        # Heliovaara & Patten share Rank 1 in ATP
        rank_1_ties = df_ties[(df_ties["tour"] == "ATP") & (df_ties["rank"] == 1)]
        assert not rank_1_ties.empty
        assert rank_1_ties["tied_competitors"].iloc[0] == 2

    def test_filter_helpers(self) -> None:
        """Verify dynamic filter dropdown helpers."""
        cats = get_filter_categories()
        assert "All" in cats
        assert len(cats) == 19  # 'All' + 18 categories

        countries = get_filter_countries()
        assert "All" in countries
        assert "Neutral" in countries
        assert len(countries) > 70

        v_countries = get_filter_venue_countries()
        assert "All" in v_countries
        assert len(v_countries) == 80  # 'All' + 79 countries


class TestDashboardCharts:
    """Test Plotly visualizer generation and non-empty figures."""

    def test_competition_charts(self) -> None:
        """Verify competition visualizers generate valid Plotly figures."""
        df_cat = get_competitions_by_category()
        fig1 = build_category_bar_chart(df_cat)
        assert isinstance(fig1, go.Figure)

        df_cross = get_format_gender_cross_tab()
        fig2 = build_format_donut_chart(df_cross)
        assert isinstance(fig2, go.Figure)

        fig3 = build_gender_format_grouped_bar(df_cross)
        assert isinstance(fig3, go.Figure)

        df_hier = get_competition_hierarchy_audit()
        fig4 = build_hierarchy_donut_chart(df_hier)
        assert isinstance(fig4, go.Figure)

    def test_venue_charts(self) -> None:
        """Verify venue visualizers generate valid Plotly figures."""
        df_v = get_venues_by_country(10)
        fig1 = build_venues_by_country_bar(df_v)
        assert isinstance(fig1, go.Figure)

        df_top = get_top_complexes_by_courts(10)
        fig2 = build_top_complexes_bar(df_top)
        assert isinstance(fig2, go.Figure)

        df_tz = get_timezone_distribution(10)
        fig3 = build_timezone_bar_chart(df_tz)
        assert isinstance(fig3, go.Figure)

    def test_player_charts(self) -> None:
        """Verify player visualizers generate valid Plotly figures."""
        df_p = get_top_countries_by_players(10)
        fig1 = build_players_by_country_bar(df_p)
        assert isinstance(fig1, go.Figure)

        fig2 = build_tour_parity_donut(500, 500)
        assert isinstance(fig2, go.Figure)

        df_neutral = get_neutral_competitors_summary()
        fig3 = build_neutral_athletes_bar(df_neutral)
        assert isinstance(fig3, go.Figure)

    def test_ranking_charts(self) -> None:
        """Verify ranking visualizers generate valid Plotly figures."""
        df_board = get_doubles_leaderboard("ATP", 10)
        fig1 = build_leaderboard_bar(df_board, "ATP", 10)
        assert isinstance(fig1, go.Figure)

        df_mov = get_ranking_movement_summary()
        fig2 = build_movement_donut_chart(df_mov)
        assert isinstance(fig2, go.Figure)

        df_stats = get_rankings_tour_statistics()
        fig3 = build_tour_points_comparison_bar(df_stats)
        assert isinstance(fig3, go.Figure)


class TestDashboardUtilities:
    """Test string formatters and badge utilities."""

    def test_format_number(self) -> None:
        assert format_number(6743) == "6,743"
        assert format_number(1234.567) == "1,234.57"
        assert format_number(None) == "N/A"

    def test_format_percentage(self) -> None:
        assert format_percentage(43.93) == "43.9%"
        assert format_percentage(None) == "0.0%"

    def test_format_movement(self) -> None:
        assert format_movement(5) == "▲ +5"
        assert format_movement(-3) == "▼ -3"
        assert format_movement(0) == "• 0"
        assert format_movement(None) == "—"

    def test_format_country_code(self) -> None:
        assert format_country_code("usa") == "USA"
        assert format_country_code(None) == "NEU"
        assert format_country_code("") == "NEU"

    def test_format_country_name(self) -> None:
        assert format_country_name("Croatia") == "Croatia"
        assert format_country_name(None) == "Neutral"
        assert format_country_name("") == "Neutral"
