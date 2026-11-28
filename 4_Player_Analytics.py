"""Page 4: Player & Demographic Analytics in Tennis Intelligence.

Global competitor demographics, national representation,
Neutral athlete protocol, and player directory.
"""

from __future__ import annotations

import streamlit as st

st.set_page_config(
    page_title="Player Analytics | Tennis Intelligence",
    page_icon="👥",
    layout="wide",
)

from dashboard.charts.player_charts import (
    build_neutral_athletes_bar,
    build_player_nationality_choropleth,
    build_players_by_country_bar,
    build_players_lollipop_chart,
    build_tour_parity_donut,
    build_tour_representation_dumbbell,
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
    get_competitor_details,
    get_country_performance_stats,
    get_country_tour_representation,
    get_filter_countries,
    get_neutral_competitors_summary,
    get_player_demographics_kpis,
    get_top_countries_by_players,
    search_players,
)


def render_player_page() -> None:
    """Render Player & Demographic Analytics page."""
    setup_page_header(
        title="Player & Demographic Analytics",
        subtitle="Global doubles competitor demographics, national representation, and Neutral athlete protocol",
        eyebrow="TENNIS INTELLIGENCE // ATHLETE INTELLIGENCE",
    )

    if not check_database_status().get("accessible"):
        st.error("Database connection unavailable. Please verify PostgreSQL is running.")
        render_footer()
        return

    # 1. Advanced KPI Cluster (Hero + Comparison + Distribution + Status)
    kpis = get_player_demographics_kpis()
    c1, c2, c3, c4 = st.columns([1.1, 1.25, 1.1, 1.0])
    with c1:
        render_hero_kpi(
            label="Ranked Competitors",
            value=f"{kpis.get('total_ranked_players', 0):,}",
            context="Active World Doubles Standings",
            badge="Q27",
            accent="#B7E36B",
        )
    with c2:
        render_comparison_kpi(
            label="Tour Quota Parity",
            value_a=f"{kpis.get('atp_players', 500)}",
            label_a="ATP",
            color_a="#38BDF8",
            value_b=f"{kpis.get('wta_players', 500)}",
            label_b="WTA",
            color_b="#F43F5E",
            context="50.0% / 50.0% Exact Roster Symmetry",
            badge="Q27",
            pct_a=50.0,
        )
    with c3:
        render_distribution_kpi(
            label="National Diversity",
            value=f"{kpis.get('distinct_countries', 71)}",
            percentage=36.4,
            context="71 countries represented; 48 Neutral athletes reported separately",
            badge="Q19",
            accent="#38BDF8",
        )
    with c4:
        render_status_kpi(
            label="Neutral Protocol",
            status_text=f"{kpis.get('neutral_players', 0)} Athletes",
            detail="4.8% of Doubles Tour • ISO NEU Protocol",
            is_healthy=True,
            badge="Q28",
        )

    st.markdown("<br>", unsafe_allow_html=True)

    # 2. Visual Row 1: Paired Tour Dumbbell & Nationality Lollipop
    col_v1, col_v2 = st.columns([1.1, 0.9])
    with col_v1:
        df_dumbbell = get_country_tour_representation(limit=12)
        fig_dumbbell = build_tour_representation_dumbbell(df_dumbbell)
        st.plotly_chart(fig_dumbbell, use_container_width=True)
        st.caption("Mapped to SQL Queries **Q18 & Q27**: Paired dumbbell chart analyzing gender representation across top tennis nations.")

    with col_v2:
        df_nations = get_top_countries_by_players(limit=10)
        fig_lollipop = build_players_lollipop_chart(df_nations, top_n=10)
        st.plotly_chart(fig_lollipop, use_container_width=True)
        st.caption("Mapped to SQL Query **Q19**: Lollipop chart highlighting ranked competitor counts and points per nation.")

    st.markdown("<br>", unsafe_allow_html=True)

    # Visual Row 2: Global Player Nationality Geographic Map
    df_nations_all = get_top_countries_by_players(limit=200)
    fig_geo = build_player_nationality_choropleth(df_nations_all)
    st.plotly_chart(fig_geo, use_container_width=True)
    st.caption("Mapped to SQL Queries **Q18 & Q19**: World choropleth mapping the 71 country groups in this ranking snapshot; Neutral athletes are shown separately.")

    st.markdown("<br>", unsafe_allow_html=True)

    # Visual Row 3: Neutral Athlete Analysis
    df_neutral = get_neutral_competitors_summary()
    fig_neutral = build_neutral_athletes_bar(df_neutral)
    st.plotly_chart(fig_neutral, use_container_width=True)
    st.caption("Mapped to SQL Query **Q28**: 48 athletes compete under neutral flag status across both circuits.")

    st.markdown("<br>", unsafe_allow_html=True)

    # 3. Interactive Data Explorer Tabs
    tab1, tab2, tab3 = st.tabs(["🔍 Competitor Directory", "🏳️ Neutral Athlete Audit (Q28)", "🌐 Country Performance Explorer (Q18)"])

    with tab1:
        st.markdown("##### Filter & Search Doubles Competitors")
        
        pf1, pf2, pf3 = st.columns([1.1, 1.7, 2.2])
        with pf1:
            sel_tour = st.selectbox("Tour Circuit", options=["All", "ATP", "WTA"], index=0)
        with pf2:
            countries = get_filter_countries()
            sel_country = st.selectbox("Country", options=countries, index=0)
        with pf3:
            min_points = st.slider("Minimum Ranking Points", min_value=0, max_value=12000, value=0, step=250)

        pf4, pf5 = st.columns([1.5, 3])
        with pf4:
            rank_range = st.slider("Rank Range", min_value=1, max_value=500, value=(1, 100))
        with pf5:
            search_name = st.text_input("Search Name / Abbreviation / ID", placeholder="e.g. Skupski, Heliovaara, Siniakova...")

        df_players = search_players(
            tour=sel_tour,
            country=sel_country,
            rank_min=rank_range[0],
            rank_max=rank_range[1],
            points_min=min_points,
            search_query=search_name,
            limit=250,
        )

        st.caption(f"Showing **{len(df_players):,}** matching players (capped at 250 rows):")
        st.dataframe(
            df_players,
            use_container_width=True,
            hide_index=True,
            column_config={
                "competitor_id": st.column_config.TextColumn("Competitor ID", width="medium"),
                "rank": st.column_config.NumberColumn("Rank", format="#%d", width="small"),
                "tour": st.column_config.TextColumn("Circuit", width="small"),
                "player_name": st.column_config.TextColumn("Player Name", width="large"),
                "country": st.column_config.TextColumn("Country", width="medium"),
                "country_code": st.column_config.TextColumn("ISO Code", width="small"),
                "abbreviation": st.column_config.TextColumn("Abbr", width="small"),
                "points": st.column_config.NumberColumn("Points", format="%d", width="medium"),
                "movement": st.column_config.NumberColumn("Movement", format="%d", width="small"),
                "competitions_played": st.column_config.NumberColumn("Tournaments", format="%d", width="small"),
            },
        )

        if not df_players.empty:
            st.markdown("##### Competitor Details Viewer")
            profile_options = {}
            for _, player_row in df_players.drop_duplicates(subset=["competitor_id", "tour"]).iterrows():
                profile_label = f"{player_row['player_name']} ({player_row['tour']}) — Rank #{player_row['rank']}"
                profile_options[profile_label] = (player_row["competitor_id"], player_row["tour"])
            selected_profile = st.selectbox("Choose a competitor to inspect", options=list(profile_options))
            detail = get_competitor_details(*profile_options[selected_profile])
            if detail:
                d1, d2, d3, d4 = st.columns(4)
                with d1:
                    st.metric("Current Rank", f"#{detail['rank']}")
                with d2:
                    st.metric("Ranking Points", f"{detail['points']:,}")
                with d3:
                    movement = int(detail["movement"])
                    st.metric("Rank Movement", f"{movement:+d}")
                with d4:
                    st.metric("Competitions Played", int(detail["competitions_played"]))
                st.caption(
                    f"{detail['player_name']} · {detail['country']} ({detail['country_code']}) · "
                    f"{detail['tour']} {detail['gender']} · Ranking snapshot Week {detail['week']}, {detail['year']}"
                )

    with tab2:
        st.markdown("##### Neutral Competitors Deep Dive (`country = 'Neutral'`)")
        st.caption(
            "Mapped to SQL Query **Q28**: 48 athletes compete under neutral designations with `country_code IS NULL`. "
            "The platform maps their display code to 'NEU' for consistent UI presentation without altering underlying database values."
        )
        st.dataframe(
            df_neutral,
            use_container_width=True,
            hide_index=True,
            column_config={
                "tour": st.column_config.TextColumn("Tour Circuit", width="medium"),
                "neutral_player_count": st.column_config.NumberColumn("Athletes Count", format="%d"),
                "highest_rank": st.column_config.NumberColumn("Top Rank", format="#%d"),
                "lowest_rank": st.column_config.NumberColumn("Lowest Rank", format="#%d"),
                "avg_rank": st.column_config.NumberColumn("Average Rank", format="%.1f"),
                "total_points": st.column_config.NumberColumn("Aggregate Points", format="%d"),
                "avg_points": st.column_config.NumberColumn("Average Points", format="%.1f"),
            },
        )
        st.info(
            "ℹ️ **Regulatory Context**: Under ATP and WTA international competition rules, athletes from designated territories "
            "compete under a neutral flag without national flags or country codes."
        )

    with tab3:
        st.markdown("##### Country-Wise Competitor Analysis")
        st.caption("All represented country groups with competitor counts, aggregate points, and average ranking points per competitor.")
        df_country_summary = get_top_countries_by_players(limit=200)
        if not df_country_summary.empty:
            country_table = df_country_summary[[
                "country", "country_code", "competitor_count", "aggregate_points", "avg_points_per_player"
            ]].rename(columns={
                "country": "Country",
                "country_code": "Code",
                "competitor_count": "Competitors",
                "aggregate_points": "Total Points",
                "avg_points_per_player": "Average Points / Competitor",
            })
            st.dataframe(
                country_table,
                use_container_width=True,
                hide_index=True,
                column_config={
                    "Competitors": st.column_config.NumberColumn("Competitors", format="%d"),
                    "Total Points": st.column_config.NumberColumn("Total Points", format="%,d"),
                    "Average Points / Competitor": st.column_config.NumberColumn("Average Points / Competitor", format="%,.1f"),
                },
            )

        st.markdown("##### Selected Country Performance Explorer")
        st.caption("Mapped to SQL Query **Q18**: Detailed player volume, total points, average points, and top rank for a selected nation:")

        sel_stat_country = st.selectbox(
            "Select Nation for In-Depth Profile",
            options=[c for c in get_filter_countries() if c != "All"],
            index=0,
        )

        stats = get_country_performance_stats(sel_stat_country)
        if stats:
            s1, s2, s3, s4 = st.columns(4)
            with s1:
                st.metric("Total Players", stats.get("competitor_count", 0))
            with s2:
                st.metric("Total Ranking Points", f"{stats.get('total_points', 0):,}")
            with s3:
                st.metric("Average Points / Player", f"{stats.get('average_points', 0):,.1f}")
            with s4:
                st.metric("Top Ranked Player", f"#{stats.get('top_rank', 'N/A')}")
        else:
            st.info("No player records found for selected nation.")

    render_footer()


if __name__ == "__main__":
    render_player_page()
