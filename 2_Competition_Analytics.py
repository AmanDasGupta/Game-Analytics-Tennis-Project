"""Page 2: Competition Analytics in Tennis Intelligence.

Tournament catalog, circuit categories, format distributions,
gender divisions, and parent hierarchy audit.
"""

from __future__ import annotations

import streamlit as st

st.set_page_config(
    page_title="Competition Analytics | Tennis Intelligence",
    page_icon="🏆",
    layout="wide",
)

from dashboard.charts.competition_charts import (
    build_category_bar_chart,
    build_category_lollipop_chart,
    build_category_treemap,
    build_format_donut_chart,
    build_gender_format_grouped_bar,
    build_gender_format_segmented_bar,
    build_hierarchy_donut_chart,
    build_hierarchy_sunburst_chart,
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
    get_competition_format_distribution,
    get_competition_hierarchy_audit,
    get_competitions_by_category,
    get_doubles_competition_stats,
    get_filter_categories,
    get_format_gender_cross_tab,
    get_root_competitions,
    search_competitions,
)


def render_competition_page() -> None:
    """Render Competition Analytics page."""
    setup_page_header(
        title="Tournament & Competition Analytics",
        subtitle="Global tournament structures, circuit tiers, format distributions, and hierarchy tree audit",
        eyebrow="TENNIS INTELLIGENCE // CIRCUIT INTELLIGENCE",
    )

    if not check_database_status().get("accessible"):
        st.error("Database connection unavailable. Please verify PostgreSQL is running.")
        render_footer()
        return

    # 1. Advanced KPI Cluster (Hero + Comparison + Distribution + Status)
    doubles_stats = get_doubles_competition_stats()
    classified_total = int(doubles_stats.get("singles_count", 0)) + int(doubles_stats.get("doubles_count", 0))
    singles_pct = round(int(doubles_stats.get("singles_count", 0)) * 100 / classified_total, 1) if classified_total else 0.0
    doubles_pct = float(doubles_stats.get("doubles_percentage", 0) or 0)
    mixed_doubles_count = int(doubles_stats.get("mixed_doubles_count", 0))
    mixed_count = int(doubles_stats.get("mixed_competition_count", 0))
    c1, c2, c3, c4 = st.columns([1.1, 1.25, 1.1, 1.0])
    with c1:
        render_hero_kpi(
            label="Total Competitions",
            value=f"{doubles_stats.get('total_competitions', 0):,}",
            context="18 Global Circuit Categories",
            badge="Q21",
            accent="#B7E36B",
        )
    with c2:
        render_comparison_kpi(
            label="Singles vs Doubles Split",
            value_a=f"{doubles_stats.get('singles_count', 0):,}",
            label_a="Singles",
            color_a="#38BDF8",
            value_b=f"{doubles_stats.get('doubles_count', 0):,}",
            label_b="Doubles",
            color_b="#B7E36B",
            context=f"{singles_pct:.1f}% Singles vs {doubles_pct:.1f}% Doubles; {mixed_doubles_count} mixed-doubles and {mixed_count} mixed events shown separately",
            badge="Q03",
            pct_a=singles_pct,
        )
    with c3:
        render_distribution_kpi(
            label="Root Tournaments",
            value="647",
            percentage=9.60,
            context="Independent Top-Level Events (Q07)",
            badge="Q07",
            accent="#A855F7",
        )
    with c4:
        render_status_kpi(
            label="Relational Feed Audit",
            status_text="90.39%",
            detail="External Parent Series IDs (Q23)",
            is_healthy=True,
            badge="Q23",
        )

    st.markdown("<br>", unsafe_allow_html=True)

    # 2. Visual Charts Row 1: Category Lollipop & Normalized Segmented Bar
    col_v1, col_v2 = st.columns([1.1, 0.9])
    with col_v1:
        df_cat = get_competitions_by_category()
        fig_cat_lollipop = build_category_lollipop_chart(df_cat, top_n=10)
        st.plotly_chart(fig_cat_lollipop, use_container_width=True)
        st.caption("Mapped to SQL Query **Q02**: Lollipop chart ranking top professional circuits by tournament volume.")

    with col_v2:
        df_format_gender = get_format_gender_cross_tab()
        fig_segmented = build_gender_format_segmented_bar(df_format_gender)
        st.plotly_chart(fig_segmented, use_container_width=True)
        st.caption("Mapped to SQL Query **Q22**: 100% normalized stacked breakdown of match format across divisions.")

    st.markdown("<br>", unsafe_allow_html=True)

    # Visual Charts Row 2: Formats Donut & Sunburst Hierarchy
    col_v3, col_v4 = st.columns([0.9, 1.1])
    with col_v3:
        fig_format = build_format_donut_chart(df_format_gender)
        st.plotly_chart(fig_format, use_container_width=True)
        st.caption("Mapped to SQL Query **Q22**: Singles, doubles, mixed-doubles, and mixed events are displayed as separate competition formats. Q03 counts only exact `doubles` records.")

    with col_v4:
        df_hierarchy = get_competition_hierarchy_audit()
        fig_sunburst = build_hierarchy_sunburst_chart(df_hierarchy)
        st.plotly_chart(fig_sunburst, use_container_width=True)
        st.caption("Mapped to SQL Query **Q23**: Multi-tier sunburst architecture mapping relational parent references.")

    st.markdown("<br>", unsafe_allow_html=True)

    # 3. Interactive Data Explorer Tabs
    tab1, tab2, tab3 = st.tabs(["🔍 Browse Competition Catalog", "🌳 Root Tournaments (Q07)", "📑 Hierarchy Audit (Q23)"])

    with tab1:
        st.markdown("##### Filter & Search Competition Catalog")
        
        # Filter controls
        fcol1, fcol2, fcol3, fcol4 = st.columns([2, 1.5, 1.5, 3])
        with fcol1:
            categories = get_filter_categories()
            selected_cat = st.selectbox("Circuit Category", options=categories, index=0)
        with fcol2:
            selected_type = st.selectbox("Format", options=["All", "singles", "doubles", "mixed_doubles", "mixed"], index=0)
        with fcol3:
            selected_gender = st.selectbox("Gender", options=["All", "men", "women", "mixed"], index=0)
        with fcol4:
            search_query = st.text_input("Search Competition Name / ID", placeholder="e.g. Wimbledon, Roland Garros, Cup...")

        df_filtered = search_competitions(
            category=selected_cat,
            comp_type=selected_type,
            gender=selected_gender,
            search_query=search_query,
            limit=250,
        )

        st.caption(f"Showing **{len(df_filtered):,}** matching tournaments (capped at 250 rows):")
        st.dataframe(
            df_filtered,
            use_container_width=True,
            hide_index=True,
            column_config={
                "competition_id": st.column_config.TextColumn("Competition ID", width="medium"),
                "competition_name": st.column_config.TextColumn("Competition Name", width="large"),
                "format": st.column_config.TextColumn("Format", width="small"),
                "gender": st.column_config.TextColumn("Division", width="small"),
                "category_name": st.column_config.TextColumn("Circuit Tier", width="medium"),
                "parent_id": st.column_config.TextColumn("Parent ID", width="medium"),
            },
        )

    with tab2:
        st.markdown("##### Top-Level Root Tournaments (`parent_id IS NULL`)")
        st.caption("Mapped to SQL Query **Q07**: Competitions that serve as top-level events with no parent hierarchy:")
        
        rf1, rf2 = st.columns(2)
        with rf1:
            rc_cat = st.selectbox("Filter Category", options=get_filter_categories(), key="rc_cat")
        with rf2:
            rc_gender = st.selectbox("Filter Gender", options=["All", "men", "women", "mixed"], key="rc_gender")

        df_roots = get_root_competitions(category=rc_cat, gender=rc_gender)
        st.write(f"Total Root Tournaments Found: **{len(df_roots):,}**")
        st.dataframe(
            df_roots,
            use_container_width=True,
            hide_index=True,
            column_config={
                "competition_id": st.column_config.TextColumn("ID", width="medium"),
                "competition_name": st.column_config.TextColumn("Tournament Name", width="large"),
                "type": st.column_config.TextColumn("Format", width="small"),
                "gender": st.column_config.TextColumn("Division", width="small"),
                "category_name": st.column_config.TextColumn("Circuit", width="medium"),
            },
        )

    with tab3:
        st.markdown("##### Tournament Hierarchy & Upstream Parent Reference Audit")
        st.caption(
            "Mapped to SQL Query **Q23**: Out of 6,743 competitions, 647 are root tournaments (no parent), "
            "1 has a parent within the snapshot, and 6,095 reference external parent series IDs outside this feed."
        )
        st.dataframe(
            df_hierarchy,
            use_container_width=True,
            hide_index=True,
            column_config={
                "hierarchy_status": st.column_config.TextColumn("Tournament Hierarchy Status", width="large"),
                "competition_count": st.column_config.NumberColumn("Competitions Count", format="%d"),
                "percentage": st.column_config.NumberColumn("Share of Total", format="%.2f%%"),
            },
        )
        st.info(
            "💡 **Data Architecture Insight**: The Sportradar Tennis API provides tournament instances with parent IDs pointing to "
            "parent series or historical season headers. This audit confirms 90.39% of records reference external parent series IDs."
        )

    render_footer()


if __name__ == "__main__":
    render_competition_page()
