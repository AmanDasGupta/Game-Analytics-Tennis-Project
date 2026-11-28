"""Tennis Intelligence - Enterprise Sports Analytics Portal.

Platform launchpad powered by Sportradar Tennis API v3 and PostgreSQL 16.
"""

from __future__ import annotations

import textwrap
import streamlit as st

st.set_page_config(
    page_title="Tennis Intelligence | Portal",
    page_icon="🎾",
    layout="wide",
    initial_sidebar_state="expanded",
)

from src.config import sync_streamlit_secrets
sync_streamlit_secrets()

from dashboard.components.kpi_cards import (
    render_compact_kpi,
    render_distribution_kpi,
    render_editorial_stat,
    render_hero_kpi,
    render_status_kpi,
)
from dashboard.components.navigation import (
    apply_custom_theme,
    get_theme_tokens,
    render_footer,
    render_sidebar_db_status,
    setup_page_header,
)
from dashboard.database import check_database_status
from dashboard.queries import get_executive_kpis



def render_project_intro_and_team(tokens: dict[str, str]) -> None:
    """Show the internship major-project introduction and four-member team."""
    import html
    import json
    from pathlib import Path

    team_path = Path(__file__).resolve().parent / "team_members.json"
    default_team = [
        {"name": "Anshu Bharti", "role": "Project Team Member"},
        {"name": "Aman Das Gupta", "role": "Project Team Member"},
        {"name": "Mrityunjay Prasad Chaurasia", "role": "Project Team Member"},
        {"name": "Rohit Sharma", "role": "Project Team Member"},
    ]
    team = default_team
    try:
        if team_path.exists():
            loaded = json.loads(team_path.read_text(encoding="utf-8"))
            if isinstance(loaded, list) and len(loaded) == 4:
                cleaned = []
                for index, member in enumerate(loaded, start=1):
                    if not isinstance(member, dict):
                        raise ValueError("Each team entry must be an object")
                    name = str(member.get("name", "")).strip()
                    role = str(member.get("role", "Project Team Member")).strip()
                    cleaned.append({
                        "name": name or f"Add Member {index} Name",
                        "role": role or "Project Team Member",
                    })
                team = cleaned
    except (OSError, ValueError, TypeError, json.JSONDecodeError):
        st.warning("Team details file could not be read. Showing default team placeholders.")

    bg = tokens.get("surface", "#151D19")
    elevated = tokens.get("elevated", "#1A2420")
    border = tokens.get("border", "#26322B")
    text_main = tokens.get("text_main", "#F0F3EF")
    text_muted = tokens.get("text_muted", "#929D96")
    accent = tokens.get("accent", "#B7E36B")

    st.markdown(
        f"""
        <style>
          .project-intro-wrap {{
            position: relative; overflow: hidden; margin: 0.25rem 0 1.25rem 0;
            padding: 1.45rem 1.55rem; border-radius: 16px;
            border: 1px solid {border};
            background: linear-gradient(125deg, {bg} 0%, {elevated} 72%, {bg} 100%);
            box-shadow: 0 8px 24px rgba(0,0,0,0.12);
          }}
          .project-intro-wrap:after {{
            content: ""; position: absolute; right: -34px; top: -42px;
            width: 230px; height: 160px; border: 2px solid {accent};
            border-radius: 12px; opacity: .16; transform: rotate(-10deg);
            background: repeating-linear-gradient(90deg, transparent 0 48px, {accent} 49px 50px, transparent 51px 98px);
            pointer-events: none;
          }}
          .project-eyebrow {{ color: {accent}; font-size: .68rem; font-weight: 800;
            letter-spacing: .16em; text-transform: uppercase; margin-bottom: .55rem; }}
          .project-intro-title {{ color: {text_main}; font-size: clamp(1.25rem, 2.5vw, 1.8rem);
            line-height: 1.18; font-weight: 800; margin: 0 0 .55rem 0; }}
          .project-intro-copy {{ color: {text_muted}; font-size: .91rem; line-height: 1.65;
            max-width: 900px; margin: 0; }}
          .project-tech-row {{ display: flex; flex-wrap: wrap; gap: .45rem; margin-top: 1rem; }}
          .project-tech-pill {{ border: 1px solid {border}; background: {elevated}; color: {text_main};
            border-radius: 999px; padding: .32rem .68rem; font-size: .72rem; font-weight: 650; }}
          .team-card {{ height: 100%; min-height: 112px; border: 1px solid {border};
            background: {bg}; border-radius: 13px; padding: .9rem .85rem;
            box-shadow: 0 3px 12px rgba(0,0,0,.08); }}
          .team-card-top {{ display:flex; align-items:center; justify-content:space-between; margin-bottom:.55rem; }}
          .team-number {{ color: {accent}; font-size:.67rem; font-weight:800; letter-spacing:.12em; }}
          .team-icon {{ width:28px; height:28px; border-radius:50%; display:flex; align-items:center;
            justify-content:center; color:{accent}; border:1px solid {border}; background:{elevated}; font-size:.9rem; }}
          .team-name {{ color:{text_main}; font-size:.91rem; line-height:1.25; font-weight:750; overflow-wrap:anywhere; }}
          .team-role {{ color:{text_muted}; font-size:.72rem; margin-top:.32rem; }}
          @media (max-width: 700px) {{ .project-intro-wrap {{ padding:1.1rem; }} }}
        </style>
        <section class="project-intro-wrap">
          <div class="project-eyebrow">🎾 Internship Major Group Project · Team of Four</div>
          <h2 class="project-intro-title">Game Analytics: Unlocking Tennis Data with SportRadar API</h2>
          <p class="project-intro-copy">
            Welcome to our Tennis Intelligence platform. This collaborative project collects
            tennis competition data from the SportRadar API, transforms structured JSON data
            with Python, stores and manages relational data in PostgreSQL, and presents
            interactive insights through Streamlit. Explore competitions, venues, player
            profiles and doubles rankings in one place.
          </p>
          <div class="project-tech-row">
            <span class="project-tech-pill">Python & Pandas</span>
            <span class="project-tech-pill">SportRadar API</span>
            <span class="project-tech-pill">PostgreSQL & SQL</span>
            <span class="project-tech-pill">Streamlit</span>
            <span class="project-tech-pill">Plotly</span>
          </div>
        </section>
        """,
        unsafe_allow_html=True,
    )

    st.markdown("#### 👥 Meet Our Team")
    st.caption("A collaborative four-member team behind this internship major project.")
    columns = st.columns(4, gap="small")
    for index, (column, member) in enumerate(zip(columns, team), start=1):
        name = html.escape(str(member.get("name", f"Add Member {index} Name")))
        role = html.escape(str(member.get("role", "Project Team Member")))
        with column:
            st.markdown(
                f"""
                <div class="team-card">
                  <div class="team-card-top">
                    <span class="team-number">MEMBER {index:02d}</span>
                    <span class="team-icon">♙</span>
                  </div>
                  <div class="team-name">{name}</div>
                  <div class="team-role">{role}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
    st.markdown("<div style='height:1rem'></div>", unsafe_allow_html=True)


def main() -> None:
    """Render main landing page with system overview, architecture, and navigation."""
    setup_page_header(
        title="Tennis Intelligence Platform",
        subtitle="Commercial-grade sports data engine powered by Sportradar Tennis API v3 & PostgreSQL 16",
        eyebrow="TENNIS INTELLIGENCE // ENTERPRISE DATA PORTAL",
    )

    tokens = get_theme_tokens()
    # >>> PROJECT INTRO AND TEAM SECTION >>>
    render_project_intro_and_team(tokens)

    # 1. Database Connection Status Check
    db_status = check_database_status()
    if not db_status.get("accessible"):
        st.error(
            "⚠️ **Database Connection Offline**: Unable to connect to PostgreSQL `tennis_analytics` database. "
            "Please ensure the database service is running on `127.0.0.1:5432`."
        )
        st.info("Run `python scripts/setup_database.py` or restart the PostgreSQL daemon to restore connectivity.")
        render_footer()
        return

    # 2. Executive Intelligence Briefing Cluster
    kpis = get_executive_kpis()
    if kpis:
        c1, c2, c3, c4 = st.columns(4)
        with c1:
            render_hero_kpi(
                label="Total Tournament Volume",
                value=f"{kpis.get('total_competitions', 0):,}",
                context=f"{kpis.get('total_categories', 0)} Circuit Categories",
                badge="Q21",
                accent=tokens["accent"],
            )
        with c2:
            render_compact_kpi(
                label="Global Tennis Courts",
                value=f"{kpis.get('total_venues', 0):,}",
                context=f"{kpis.get('total_complexes', 0):,} Facilities • {kpis.get('total_venue_countries', 0)} Nations",
                badge="Q24",
                accent=tokens["accent_atp"],
            )
        with c3:
            render_distribution_kpi(
                label="Ranked Competitors",
                value=f"{kpis.get('total_players', 0):,}",
                percentage=50.0,
                context=f"{kpis.get('atp_players', 0)} ATP • {kpis.get('wta_players', 0)} WTA (50/50 Parity)",
                badge="Q27",
                accent=tokens["accent_purple"],
            )
        with c4:
            render_status_kpi(
                label="Neutral Athletes",
                status_text=f"{kpis.get('neutral_players', 0):,} Athletes",
                detail="4.8% of Doubles Tour • ISO NEU Protocol",
                badge="Q28",
                is_healthy=True,
            )

        country_col, points_col = st.columns(2)
        with country_col:
            render_compact_kpi(
                label="Player Countries Represented",
                value=f"{kpis.get('total_player_countries', 0):,}",
                context="Country groups in the doubles ranking snapshot; Neutral athletes shown separately",
                badge="Q27",
                accent=tokens["accent_atp"],
            )
        with points_col:
            render_compact_kpi(
                label="Highest Ranking Points",
                value=f"{kpis.get('highest_ranking_points', 0):,}",
                context=f"{kpis.get('highest_point_competitors') or 'Top-ranked competitor'} · current supplied snapshot",
                badge="Q20",
                accent=tokens["accent_wta"],
            )

    st.markdown("<br>", unsafe_allow_html=True)

    # 3. Interactive Module Launchpad
    st.markdown("### 📊 Intelligence Modules")
    st.caption("Click any module below or use the sidebar on the left to launch dedicated analytical views:")

    col1, col2, col3 = st.columns(3)

    with col1:
        st.markdown(
            f"""
            <div style='background: {tokens["surface"]}; border: 1px solid {tokens["border"]}; border-radius: 6px; padding: 1.25rem; margin-bottom: 0.75rem; box-shadow: {tokens["card_shadow"]};'>
                <div style='font-size: 0.70rem; font-weight: 700; text-transform: uppercase; letter-spacing: 0.08em; color: {tokens["accent"]};'>MODULE 01</div>
                <h4 style='color: {tokens["text_main"]}; margin-top: 0.35rem; font-size: 1.15rem; font-weight: 700;'>📈 Executive Overview</h4>
                <p style='color: {tokens["text_muted"]}; font-size: 0.85rem; line-height: 1.5; margin-top: 0.5rem;'>
                    Executive briefing, circuit tournament volume, global venue infrastructure density, 
                    tour parity indexes, and comparative point distributions.
                </p>
                <div style='color: {tokens["text_dim"]}; font-size: 0.75rem; margin-top: 1rem; border-top: 1px solid {tokens["border"]}; padding-top: 0.75rem;'>
                    <b>Mapped Queries:</b> Q02, Q13, Q19, Q21, Q24, Q27, Q31
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.page_link("pages/1_Overview.py", label="Launch Module 01: Executive Overview →", icon="📈", use_container_width=True)

    with col2:
        st.markdown(
            f"""
            <div style='background: {tokens["surface"]}; border: 1px solid {tokens["border"]}; border-radius: 6px; padding: 1.25rem; margin-bottom: 0.75rem; box-shadow: {tokens["card_shadow"]};'>
                <div style='font-size: 0.70rem; font-weight: 700; text-transform: uppercase; letter-spacing: 0.08em; color: {tokens["accent_atp"]};'>MODULE 02</div>
                <h4 style='color: {tokens["text_main"]}; margin-top: 0.35rem; font-size: 1.15rem; font-weight: 700;'>🏆 Competition Analytics</h4>
                <p style='color: {tokens["text_muted"]}; font-size: 0.85rem; line-height: 1.5; margin-top: 0.5rem;'>
                    Tournament catalog explorer, circuit category distribution, singles vs doubles split, 
                    gender division matrix, and parent series hierarchy audit.
                </p>
                <div style='color: {tokens["text_dim"]}; font-size: 0.75rem; margin-top: 1rem; border-top: 1px solid {tokens["border"]}; padding-top: 0.75rem;'>
                    <b>Mapped Queries:</b> Q01–Q07, Q21–Q23
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.page_link("pages/2_Competition_Analytics.py", label="Launch Module 02: Competition Analytics →", icon="🏆", use_container_width=True)

    with col3:
        st.markdown(
            f"""
            <div style='background: {tokens["surface"]}; border: 1px solid {tokens["border"]}; border-radius: 6px; padding: 1.25rem; margin-bottom: 0.75rem; box-shadow: {tokens["card_shadow"]};'>
                <div style='font-size: 0.70rem; font-weight: 700; text-transform: uppercase; letter-spacing: 0.08em; color: {tokens["accent_amber"]};'>MODULE 03</div>
                <h4 style='color: {tokens["text_main"]}; margin-top: 0.35rem; font-size: 1.15rem; font-weight: 700;'>🏟️ Venue & Complex Analytics</h4>
                <p style='color: {tokens["text_muted"]}; font-size: 0.85rem; line-height: 1.5; margin-top: 0.5rem;'>
                    789 complexes, 4,196 individual courts, global timezone coverage, 
                    top court facilities (e.g. Buenos Aires 29 courts), and zero-court facility audits.
                </p>
                <div style='color: {tokens["text_dim"]}; font-size: 0.75rem; margin-top: 1rem; border-top: 1px solid {tokens["border"]}; padding-top: 0.75rem;'>
                    <b>Mapped Queries:</b> Q08–Q14, Q24–Q26
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.page_link("pages/3_Venue_Analytics.py", label="Launch Module 03: Venue Analytics →", icon="🏟️", use_container_width=True)

    st.markdown("<br>", unsafe_allow_html=True)
    col4, col5 = st.columns(2)

    with col4:
        st.markdown(
            f"""
            <div style='background: {tokens["surface"]}; border: 1px solid {tokens["border"]}; border-radius: 6px; padding: 1.25rem; margin-bottom: 0.75rem; box-shadow: {tokens["card_shadow"]};'>
                <div style='font-size: 0.70rem; font-weight: 700; text-transform: uppercase; letter-spacing: 0.08em; color: {tokens["accent_wta"]};'>MODULE 04</div>
                <h4 style='color: {tokens["text_main"]}; margin-top: 0.35rem; font-size: 1.15rem; font-weight: 700;'>👥 Player & Demographic Analytics</h4>
                <p style='color: {tokens["text_muted"]}; font-size: 0.85rem; line-height: 1.5; margin-top: 0.5rem;'>
                    Demographics across 1,000 ranked doubles competitors, national athlete density, 
                    ISO country code mapping, Neutral athlete protocol (48 athletes), and directory lookup.
                </p>
                <div style='color: {tokens["text_dim"]}; font-size: 0.75rem; margin-top: 1rem; border-top: 1px solid {tokens["border"]}; padding-top: 0.75rem;'>
                    <b>Mapped Queries:</b> Q15, Q18, Q19, Q27, Q28
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.page_link("pages/4_Player_Analytics.py", label="Launch Module 04: Player Analytics →", icon="👥", use_container_width=True)

    with col5:
        st.markdown(
            f"""
            <div style='background: {tokens["surface"]}; border: 1px solid {tokens["border"]}; border-radius: 6px; padding: 1.25rem; margin-bottom: 0.75rem; box-shadow: {tokens["card_shadow"]};'>
                <div style='font-size: 0.70rem; font-weight: 700; text-transform: uppercase; letter-spacing: 0.08em; color: {tokens["accent"]};'>MODULE 05</div>
                <h4 style='color: {tokens["text_main"]}; margin-top: 0.35rem; font-size: 1.15rem; font-weight: 700;'>🏅 Ranking & Leaderboard Analytics</h4>
                <p style='color: {tokens["text_muted"]}; font-size: 0.85rem; line-height: 1.5; margin-top: 0.5rem;'>
                    Official ATP & WTA doubles leaderboards, World #1 snapshot leaders, 
                    ranking movement dynamics (Climbers vs Droppers), and competitive tie parity analysis.
                </p>
                <div style='color: {tokens["text_dim"]}; font-size: 0.75rem; margin-top: 1rem; border-top: 1px solid {tokens["border"]}; padding-top: 0.75rem;'>
                    <b>Mapped Queries:</b> Q16, Q17, Q20, Q29, Q30, Q31, Q32
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.page_link("pages/5_Ranking_Analytics.py", label="Launch Module 05: Ranking Analytics →", icon="🏅", use_container_width=True)

    st.markdown("<br>", unsafe_allow_html=True)

    # 4. System Architecture & Relational Schema Summary
    with st.expander("⚙️ System Architecture & Relational Inventory (13,746 Records)", expanded=False):
        st.markdown(
            """
            #### Enterprise Data Pipeline
            1. **Data Ingestion**: Multi-endpoint Sportradar Tennis API v3 extractor with rate limiting, exponential backoff, and JSON raw payload persistence.
            2. **Normalization & ETL**: Python parsing pipelines extracting typed relational entities.
            3. **Relational Database**: PostgreSQL 16 relational database `tennis_analytics` with 6 relational tables, strict primary and foreign key constraints, and UTF-8 encoding.
            4. **SQL Analytics Engine**: 32 validated analytical queries profiled with `EXPLAIN ANALYZE` covering competitions, facilities, demographics, and leaderboard rankings.
            5. **Tennis Intelligence**: High-performance Streamlit UI with cached query execution (`@st.cache_data`), responsive Plotly charts, and parameter-safe filtering.
            
            #### Relational Table Inventory
            | Table Name | Primary Key | Total Records | Foreign Keys / Description |
            | :--- | :--- | :--- | :--- |
            | `categories` | `category_id` | **18** | Circuit level definitions (ATP, WTA, ITF, Challenger) |
            | `competitions` | `competition_id` | **6,743** | Tournament catalog with category reference & parent hierarchy |
            | `complexes` | `complex_id` | **789** | Multi-court physical sports complex facilities |
            | `venues` | `venue_id` | **4,196** | Individual tennis courts with complex parent & city/timezone metadata |
            | `competitors` | `competitor_id` | **1,000** | ATP & WTA ranked doubles athletes with national representation |
            | `competitor_rankings` | `rank_id` | **1,000** | Point standings, rank movement, and tournament volume snapshot |
            """
        )

    render_footer()


if __name__ == "__main__":
    main()
