"""Page 3: Venue & Complex Analytics in Tennis Intelligence.

Tennis facility capacities, global court distribution,
timezones, and facility data quality audits.
"""

from __future__ import annotations

import streamlit as st

st.set_page_config(
    page_title="Venue & Complex Analytics | Tennis Intelligence",
    page_icon="🏟️",
    layout="wide",
)

from dashboard.charts.venue_charts import (
    build_timezone_bar_chart,
    build_top_complexes_bar,
    build_top_complexes_lollipop,
    build_venues_by_country_bar,
    build_venues_choropleth_map,
    build_venues_treemap,
)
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
    get_complex_capacity_stats,
    get_filter_venue_countries,
    get_timezone_distribution,
    get_top_complexes_by_courts,
    get_venue_demographics_kpis,
    get_venues_by_country,
    get_zero_court_complexes,
    search_venues,
)


def render_venue_page() -> None:
    """Render Venue & Complex Analytics page."""
    setup_page_header(
        title="Venue & Complex Infrastructure",
        subtitle="Global tennis facility footprints, court capacities, timezones, and data quality audits",
        eyebrow="TENNIS INTELLIGENCE // INFRASTRUCTURE",
    )

    if not check_database_status().get("accessible"):
        st.error("Database connection unavailable. Please verify PostgreSQL is running.")
        render_footer()
        return

    # 1. Advanced KPI Cluster (Hero + Distribution + Comparison + Status)
    demo_kpis = get_venue_demographics_kpis()
    cap_stats = get_complex_capacity_stats()

    c1, c2, c3, c4 = st.columns([1.1, 1.25, 1.1, 1.0])
    with c1:
        render_hero_kpi(
            label="Total Playing Courts",
            value=f"{cap_stats.get('total_venues', 0):,}",
            context=f"Spread over {demo_kpis.get('distinct_cities', 0):,} Global Cities",
            badge="Q24",
            accent="#B7E36B",
        )
    with c2:
        render_distribution_kpi(
            label="Complex Infrastructure",
            value=f"{cap_stats.get('total_complexes', 0):,}",
            percentage=79.6,
            context=f"628 with active courts • {demo_kpis.get('distinct_countries', 0)} Nations",
            badge="Q24",
            accent="#38BDF8",
        )
    with c3:
        render_comparison_kpi(
            label="Court Capacity Ratio",
            value_a=f"{cap_stats.get('avg_venues_per_complex', 0)}",
            label_a="Avg Courts",
            color_a="#38BDF8",
            value_b=f"{cap_stats.get('max_venues_per_complex', 0)}",
            label_b="Max (BA)",
            color_b="#B7E36B",
            context="Buenos Aires Lawn Tennis leads with 29 courts (Q25)",
            badge="Q25",
            pct_a=40.0,
        )
    with c4:
        render_status_kpi(
            label="Zero-Court Complexes",
            status_text=f"{cap_stats.get('complexes_with_zero_venues', 0):,} Facilities",
            detail="20.4% Feed Audit (Administrative) (Q26)",
            is_healthy=False,
            badge="Q26",
        )

    st.markdown("<br>", unsafe_allow_html=True)

    # 2. Visual Charts Row 1: Capacity Lollipop & Infrastructure Treemap
    col_v1, col_v2 = st.columns([1.1, 0.9])
    with col_v1:
        df_top_comp = get_top_complexes_by_courts(limit=10)
        fig_top_lollipop = build_top_complexes_lollipop(df_top_comp, top_n=10)
        st.plotly_chart(fig_top_lollipop, use_container_width=True)
        st.caption("Mapped to SQL Queries **Q09 & Q12**: Lollipop chart ranking individual complexes by court capacity.")

    with col_v2:
        df_country = get_venues_by_country(limit=25)
        fig_venues_treemap = build_venues_treemap(df_country, top_n=20)
        st.plotly_chart(fig_venues_treemap, use_container_width=True)
        st.caption("Mapped to SQL Query **Q13**: Treemap displaying national playing court capacity and complex volume.")

    st.markdown("<br>", unsafe_allow_html=True)

    # Visual Charts Row 2: Timezone Spread
    df_tz = get_timezone_distribution(limit=12)
    fig_tz = build_timezone_bar_chart(df_tz, top_n=12)
    st.plotly_chart(fig_tz, use_container_width=True)
    st.caption("Mapped to SQL Query **Q11**: Active tournament courts concentrated heavily in European and Americas timezones.")

    st.markdown("<br>", unsafe_allow_html=True)

    # 3. Interactive Data Explorer Tabs
    tab1, tab2, tab3 = st.tabs(["🔍 Venue & Court Directory", "🏅 Court Capacity Leaderboard (Q09)", "⚠️ Zero-Court Complexes (Q26)"])

    with tab1:
        st.markdown("##### Filter & Search Playing Venues")
        
        vf1, vf2 = st.columns([2, 3])
        with vf1:
            countries = get_filter_venue_countries()
            selected_country = st.selectbox("Filter Country", options=countries, index=0)
        with vf2:
            search_term = st.text_input("Search Court, Facility, or Venue ID", placeholder="e.g. Centre Court, Roland Garros, Flushing Meadows...")

        df_venues = search_venues(
            country=selected_country,
            search_query=search_term,
            limit=250,
        )

        st.caption(f"Showing **{len(df_venues):,}** matching venues (capped at 250 rows):")
        st.dataframe(
            df_venues,
            use_container_width=True,
            hide_index=True,
            column_config={
                "venue_id": st.column_config.TextColumn("Venue ID", width="medium"),
                "venue_name": st.column_config.TextColumn("Court / Venue Name", width="large"),
                "complex_name": st.column_config.TextColumn("Complex Facility", width="large"),
                "city_name": st.column_config.TextColumn("City", width="medium"),
                "country_name": st.column_config.TextColumn("Country", width="medium"),
                "timezone": st.column_config.TextColumn("IANA Timezone", width="medium"),
            },
        )

    with tab2:
        st.markdown("##### Top Facilities by Number of Courts (`(complex_id, complex_name)`)")
        st.caption(
            "Mapped to SQL Queries **Q09** & **Q12**: Explicitly grouped by unique `(complex_id, complex_name)` "
            "to prevent conflating facilities sharing identical names (such as 5 distinct 'National Tennis Center' venues)."
        )
        df_capacity = get_top_complexes_by_courts(limit=30)
        st.dataframe(
            df_capacity,
            use_container_width=True,
            hide_index=True,
            column_config={
                "complex_id": st.column_config.TextColumn("Complex ID", width="medium"),
                "complex_name": st.column_config.TextColumn("Facility Name", width="large"),
                "city_name": st.column_config.TextColumn("City", width="medium"),
                "country_name": st.column_config.TextColumn("Country", width="medium"),
                "court_count": st.column_config.NumberColumn("Total Courts", format="%d"),
            },
        )

    with tab3:
        st.markdown("##### Data Quality Audit: Complexes Without Associated Courts (Q26)")
        st.caption(
            "Mapped to SQL Query **Q26**: 161 complexes in the Sportradar feed exist as parent entities "
            "without individual court listings in the `venues` feed."
        )
        df_zero = get_zero_court_complexes(limit=100)
        st.dataframe(
            df_zero,
            use_container_width=True,
            hide_index=True,
            column_config={
                "complex_id": st.column_config.TextColumn("Complex ID", width="medium"),
                "complex_name": st.column_config.TextColumn("Complex Name", width="large"),
            },
        )
        st.info(
            "💡 **Data Engineering Finding**: These 161 complexes represent administrative facility groupings "
            "where specific sub-court identifiers are not published in the tournament feed."
        )

    render_footer()


if __name__ == "__main__":
    render_venue_page()
