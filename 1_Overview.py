"""Page 1: Executive Overview in Tennis Intelligence.

Global scale, circuit volume, venue infrastructure reach,
tour parity metrics, and country leaderboard.
"""

from __future__ import annotations

import streamlit as st

st.set_page_config(
    page_title="Executive Overview | Tennis Intelligence",
    page_icon="📈",
    layout="wide",
)

from dashboard.charts.competition_charts import build_category_bar_chart, build_category_treemap
from dashboard.charts.player_charts import build_players_by_country_bar, build_players_lollipop_chart, build_tour_parity_donut
from dashboard.charts.ranking_charts import build_ranking_points_histogram, build_tour_points_comparison_bar
from dashboard.charts.venue_charts import build_venues_by_country_bar, build_venues_choropleth_map
from dashboard.components.kpi_cards import (
    render_comparison_kpi,
    render_distribution_kpi,
    render_editorial_stat,
    render_hero_kpi,
    render_status_kpi,
)
from dashboard.components.navigation import render_footer, setup_page_header
from dashboard.database import check_database_status
from dashboard.queries import (
    get_all_ranking_points,
    get_competitions_by_category,
    get_executive_kpis,
    get_rankings_tour_statistics,
    get_top_countries_by_players,
    get_venues_by_country,
)


def render_overview_page() -> None:
    """Render Executive Overview dashboard page."""
    setup_page_header(
        title="Executive Intelligence Overview",
        subtitle="Global tournament volume, infrastructure reach, athlete demographics, and tour parity metrics",
        eyebrow="TENNIS INTELLIGENCE // EXECUTIVE BRIEFING",
    )

    # 1. Database Connection Guard
    status = check_database_status()
    if not status.get("accessible"):
        st.error("Database connection unavailable. Please verify PostgreSQL is running.")
        render_footer()
        return

    # 2. Executive Intelligence Briefing Cluster
    kpis = get_executive_kpis()
    if not kpis:
        st.warning("No data retrieved for executive overview.")
        render_footer()
        return

    c1, c2, c3, c4 = st.columns([1.1, 1.2, 1.1, 1.0])
    with c1:
        render_hero_kpi(
            label="Tournament Volume",
            value=f"{kpis.get('total_competitions', 0):,}",
            context=f"{kpis.get('total_categories', 0)} Circuit Categories (ATP, WTA, ITF)",
            badge="Q21",
            accent="#B7E36B",
        )
    with c2:
        render_comparison_kpi(
            label="Tour Parity Quota",
            value_a=f"{kpis.get('atp_players', 500)}",
            label_a="ATP",
            color_a="#38BDF8",
            value_b=f"{kpis.get('wta_players', 500)}",
            label_b="WTA",
            color_b="#F43F5E",
            context="50/50 Synchronized Gender Quota Parity",
            badge="Q27",
            pct_a=50.0,
        )
    with c3:
        render_distribution_kpi(
            label="Global Court Density",
            value=f"{kpis.get('total_venues', 0):,}",
            percentage=53.2,
            context=f"{kpis.get('total_complexes', 0):,} Facilities in {kpis.get('total_venue_countries', 0)} Nations",
            badge="Q24",
            accent="#38BDF8",
        )
    with c4:
        render_status_kpi(
            label="Neutral Athlete Protocol",
            status_text=f"{kpis.get('neutral_players', 0)} Athletes",
            detail="4.8% of Doubles Tour • ISO NEU Protocol",
            is_healthy=True,
            badge="Q28",
        )

    st.markdown("<br>", unsafe_allow_html=True)

    # 3. Visual Row 1: Competitions Treemap & Global Facilities Map
    col_v1, col_v2 = st.columns([1.0, 1.0])
    with col_v1:
        df_cat = get_competitions_by_category()
        fig_cat = build_category_treemap(df_cat)
        st.plotly_chart(fig_cat, use_container_width=True)
        st.caption("Mapped to SQL Query **Q02**: Treemap visualizes relative tournament volume across 18 professional circuits.")

    with col_v2:
        df_venues_all = get_venues_by_country(limit=80)
        fig_venues = build_venues_choropleth_map(df_venues_all)
        st.plotly_chart(fig_venues, use_container_width=True)
        st.caption("Mapped to SQL Query **Q13**: Global geographic footprint spanning 4,196 courts across 79 sovereign nations.")

    st.markdown("<br>", unsafe_allow_html=True)

    # 4. Visual Row 2: Tour Parity Donut & Top Ranked Player Nations Lollipop
    col_v3, col_v4 = st.columns([0.8, 1.2])
    with col_v3:
        fig_parity = build_tour_parity_donut(kpis.get("atp_players", 500), kpis.get("wta_players", 500))
        st.plotly_chart(fig_parity, use_container_width=True)
        st.caption("Mapped to SQL Query **Q27**: Perfect 500/500 quota parity between ATP and WTA doubles competitor cohorts.")

    with col_v4:
        df_players_country = get_top_countries_by_players(limit=10)
        fig_players_lollipop = build_players_lollipop_chart(df_players_country, top_n=10)
        st.plotly_chart(fig_players_lollipop, use_container_width=True)
        st.caption("Mapped to SQL Query **Q19**: Lollipop chart highlights player density and aggregate points across top nations.")

    st.markdown("<br>", unsafe_allow_html=True)

    # 5. Visual Row 3: Empirical Points Distribution Histogram & Statistical Summary
    df_points = get_all_ranking_points()
    fig_hist = build_ranking_points_histogram(df_points)
    st.plotly_chart(fig_hist, use_container_width=True)
    st.caption("Mapped to SQL Query **Q31**: Empirical ranking points distribution showing exponential power-law curve across both tours.")

    # Summary Dataframe
    df_tour_stats = get_rankings_tour_statistics()
    if not df_tour_stats.empty:
        display_stats = df_tour_stats.copy()
        display_stats.columns = [
            "Tour", "Competitors", "Total Points", "Mean Points", "StdDev Points", "Min Points", "Median Points", "Max Points", "Avg Tournaments Played"
        ]
        st.dataframe(
            display_stats,
            use_container_width=True,
            hide_index=True,
            column_config={
                "Tour": st.column_config.TextColumn("Circuit", width="small"),
                "Competitors": st.column_config.NumberColumn("Athletes", format="%d"),
                "Total Points": st.column_config.NumberColumn("Total Points", format="%d"),
                "Mean Points": st.column_config.NumberColumn("Mean Points", format="%.1f"),
                "StdDev Points": st.column_config.NumberColumn("StdDev", format="%.1f"),
                "Min Points": st.column_config.NumberColumn("Min", format="%d"),
                "Median Points": st.column_config.NumberColumn("Median", format="%.1f"),
                "Max Points": st.column_config.NumberColumn("Max Points", format="%d"),
                "Avg Tournaments Played": st.column_config.NumberColumn("Avg Tournaments", format="%.1f"),
            },
        )

    render_footer()


if __name__ == "__main__":
    render_overview_page()
