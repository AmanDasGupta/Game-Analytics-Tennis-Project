# Tennis Intelligence Platform: End-to-End Sports Analytics Engineering Report

**Internship Project Title:** Game Analytics — Unlocking Tennis Data with SportRadar API  
**Project Workspace:** Local Windows project folder (see the README setup guide)  
**Project Team:** Anshu Bharti, Aman Das Gupta, Mrityunjay Prasad Chaurasia, Rohit Sharma  
**Document Update Date:** November 28, 2026  
**Document Classification:** Final Project Comprehensive Engineering Report  

---

## Table of Contents
1. [Introduction](#1-introduction)
2. [Problem Statement](#2-problem-statement)
3. [Objectives](#3-objectives)
4. [System Architecture](#4-system-architecture)
5. [SportRadar API Integration](#5-sportradar-api-integration)
6. [Data Extraction & Preprocessing](#6-data-extraction--preprocessing)
7. [Database Design & Relational Schema](#7-database-design--relational-schema)
8. [SQL Analytics & Query Taxonomy](#8-sql-analytics--query-taxonomy)
9. [Streamlit Dashboard Implementation](#9-streamlit-dashboard-implementation)
10. [Testing, Validation & Quality Assurance](#10-testing-validation--quality-assurance)
11. [Analytical Results & Domain Insights](#11-analytical-results--domain-insights)
12. [Technical Challenges & Engineering Solutions](#12-technical-challenges--engineering-solutions)
13. [System Limitations](#13-system-limitations)
14. [Future Engineering Improvements](#14-future-engineering-improvements)
15. [Conclusion](#15-conclusion)

---

## Project Team

This is a four-member internship major group project. The landing portal and this report identify the team in the agreed display order:

1. Anshu Bharti
2. Aman Das Gupta
3. Mrityunjay Prasad Chaurasia
4. Rohit Sharma

## 1. Introduction

Modern sports analytics demands high-velocity ingestion, normalized relational persistence, and interactive data visualization capable of serving sports analysts, scouts, tournament organizers, and broadcast media. The **Tennis Intelligence Platform** is a commercial-grade sports analytics application engineered to ingest, model, validate, analyze, and visualize global professional tennis data provided by the official **Sportradar Tennis API v3**.

Spanning the global ATP, WTA, and ITF tennis circuits, this project establishes a scalable data engineering pipeline that transforms raw nested JSON payloads into a high-performance PostgreSQL 16 database, validated across 32 analytical SQL queries, and surfaces intelligence through a multi-theme Streamlit analytics dashboard.

---

## 2. Problem Statement

Raw sports API feeds present significant data engineering hurdles:
1. **Hierarchical and Nested Structures**: Tennis data models (tournaments, parent series, complexes, courts, rankings) are delivered in deeply nested JSON documents that cannot be directly queried using standard analytical tools.
2. **API Tier Quota Constraints**: Developer trial tiers enforce strict rate limits (1 request per second) and request caps, requiring resilient client-side throttling, exponential backoff, and robust error recovery.
3. **Data Quality Anomalies**: Real-world sports feeds contain edge-case anomalies, such as orphaned parent tournament references, multi-court complex variations, facilities without registered courts, and stateless athletes participating under neutral flag designations.
4. **Disjointed Presentation**: Off-the-shelf dashboards often present generic visualizations with repetitive KPI patterns, inadequate visual hierarchies, and brittle theme styling that breaks upon user interaction.

The objective was to solve these problems by architecting a reliable, automated end-to-end analytics platform from API ingestion to interactive visualization.

---

## 3. Objectives

The project adhered to five primary engineering goals:
1. **Automated Data Pipeline (Phase 1)**: Engineer a modular Python client to harvest competitions, complex infrastructure, and doubles rankings while strictly observing rate limits and retry protocols.
2. **Normalized Relational Warehouse (Phase 2)**: Design, migrate, and populate a PostgreSQL 16 schema in Third Normal Form (3NF), guaranteeing primary/foreign key integrity, B-Tree index acceleration, and idempotent loading across 13,746 records.
3. **SQL Analytics Suite (Phase 3)**: Develop and document 32 analytical queries (Q01–Q32) across four sports business domains. Historical benchmark results are retained for 30 unchanged queries; revised Q03 and Q05 have fresh local timings recorded in `docs/analytics/Q03_Q05_BENCHMARK_RESULTS.md`.
4. **Interactive Multi-Theme Dashboard (Phase 4 & 4.1)**: Build a multi-page Streamlit portal equipped with responsive Plotly visualizations (treemaps, choropleths, lollipops, histograms) and a dynamic Dark/Light theme system.
5. **Final Audit & Packaging (Phase 5)**: Consolidate project documentation, run regression tests, verify local API connectivity and dashboard pages, and prepare the repository for GitHub submission.

---

## 4. System Architecture

The platform follows a layered, decoupled service architecture:

```
┌───────────────────────────────────────────────────────────────────────────┐
│                    SPORTRADAR TENNIS API v3 (REST)                        │
│   /competitions.json      /complexes.json      /doubles_rankings.json     │
└─────────────────────────────────────┬─────────────────────────────────────┘
                                      │ HTTP/1.1 (Rate Throttled 1.1s)
                                      ▼
┌───────────────────────────────────────────────────────────────────────────┐
│                     EXTRACTION & ETL LAYER (Python 3.13)                  │
│  • src/api_client.py     Token bucket rate limiter & retry backoff        │
│  • src/collectors/       Raw JSON ingestion to data/raw/                  │
│  • src/processors/       Data flattening, normalization, ISO mapping      │
│  • src/utils/            CSV export to data/processed/ & validation       │
└─────────────────────────────────────┬─────────────────────────────────────┘
                                      │ Copy / Ingestion
                                      ▼
┌───────────────────────────────────────────────────────────────────────────┐
│                   RELATIONAL WAREHOUSE (PostgreSQL 16)                    │
│                     Database: tennis_analytics                            │
│  • categories (18)         • complexes (789)      • competitors (1,000)   │
│  • competitions (6,743)    • venues (4,196)       • rankings (1,000)      │
│  -----------------------------------------------------------------------  │
│  • B-Tree Indexes          • 3NF Foreign Keys     • 13,746 Records        │
└─────────────────────────────────────┬─────────────────────────────────────┘
                                      │ psycopg3 Connection Pooling
                                      ▼
┌───────────────────────────────────────────────────────────────────────────┐
│                    ANALYTICS & SERVING ENGINE                             │
│  • sql/05_analytics_queries.sql     32 Optimized Analytical Queries       │
│  • dashboard/queries.py             Cached Analytical Data Layer          │
└─────────────────────────────────────┬─────────────────────────────────────┘
                                      │ DataFrame Caching (@st.cache_data)
                                      ▼
┌───────────────────────────────────────────────────────────────────────────┐
│               STREAMLIT PRESENTATION LAYER ("Tennis Intelligence")         │
│  • app.py                           Main Landing Portal & KPI Overview    │
│  • pages/1_Overview.py              Executive Briefing & Tour Footprint   │
│  • pages/2_Competition_Analytics.py Circuit Catalog & Format Explorer     │
│  • pages/3_Venue_Analytics.py       Facilities & Global Court Capacity    │
│  • pages/4_Player_Analytics.py      Demographics & Neutral Flag Protocol  │
│  • pages/5_Ranking_Analytics.py     ATP/WTA Leaderboards & Parity Audit   │
│  -----------------------------------------------------------------------  │
│  • Dark / Light Theme Engine        • Plotly Sports Visualizations        │
└───────────────────────────────────────────────────────────────────────────┘
```

---

## 5. SportRadar API Integration

### 5.1. Endpoints Utilized
The extraction pipeline interfaces with three core Sportradar Tennis API v3 endpoints:
1. `GET /{access_level}/v3/{language}/competitions.json` (Competitions Catalog): Retrieves the global catalog of 6,743 competitions, tournament levels, gender specifications, and category relationships.
2. `GET /{access_level}/v3/{language}/complexes.json` (Complex Infrastructure): Extracts 789 international tennis facilities and their 4,196 constituent court venues.
3. `GET /{access_level}/v3/{language}/double_competitors_rankings.json` (Doubles Leaderboards): Ingests the top 500 ATP and top 500 WTA professional doubles rankings, competitive points, and week-over-week rank movements.

### 5.2. Rate Limiting & Backoff Implementation
The trial API tier enforces a strict limit of 1 request per second. The client (`src/api_client.py`) employs a proactive token bucket mechanism:
- A sleep interval of `1.1 seconds` is enforced between consecutive network calls.
- Automatic retries handle transient faults (`HTTP 429 Too Many Requests`, `HTTP 500/502/503/504`) using exponential backoff:
  $$\Delta t = \text{base\_delay} \times 2^{\text{attempt}} + \text{jitter}$$
- Client errors (`HTTP 401 Unauthorized`, `HTTP 403 Forbidden`, `HTTP 404 Not Found`) immediately terminate execution with clear logging to avoid wasting quotas.

---

## 6. Data Extraction & Preprocessing

Raw JSON documents were saved to `data/raw/` and processed into normalized, comma-separated tables in `data/processed/`:

1. **Hierarchy Flattening**:
   - `competitions`: Extracted `id`, `name`, `parent_id`, `type` (singles/doubles/mixed), `gender` (men/women), and foreign key `category_id`; `parent_id` is retained as a logical upstream reference because many referenced series are outside this feed.
   - `complexes`: Extracted complex identifiers and facility names.
   - `venues`: Unnested the child array `venues[]` embedded within each complex object, preserving parent `complex_id`, court names, city names, country names, ISO country codes, and timezones.
2. **Athlete & Ranking Uncoupling**:
   - Player profiles (`competitor_id`, `name`, `country`, `country_code`) were extracted into a distinct `competitors` entity.
   - Ranking snapshot telemetry (`rank`, `movement`, `points`, `competitions_played`, `tour`) was captured in `competitor_rankings`.
3. **Data Sanitization & Protocol Compliance**:
   - Russian and Belarusian athletes competing under the international neutral athlete protocol were standardized: `country = 'Neutral'` and `country_code = NULL` (preserving ISO 3166 compliance without fabricating fake country codes).
   - Empty string values and missing properties were converted to explicit SQL `NULL`s.

---

## 7. Database Design & Relational Schema

The PostgreSQL database (`tennis_analytics`) implements a Third Normal Form (3NF) relational architecture across six tables:

```mermaid
erDiagram
    categories ||--o{ competitions : classifies
    competitions ||--o{ competitions : "parent hierarchy"
    complexes ||--o{ venues : contains
    competitors ||--o{ competitor_rankings : holds
    
    categories {
        VARCHAR(64) category_id PK
        VARCHAR(128) category_name
    }
    competitions {
        VARCHAR(64) competition_id PK
        VARCHAR(256) competition_name
        VARCHAR(50) parent_id (logical upstream reference; not an FK)
        VARCHAR(32) type
        VARCHAR(16) gender
        VARCHAR(64) category_id FK
    }
    complexes {
        VARCHAR(64) complex_id PK
        VARCHAR(256) complex_name
    }
    venues {
        VARCHAR(64) venue_id PK
        VARCHAR(256) venue_name
        VARCHAR(128) city_name
        VARCHAR(128) country_name
        VARCHAR(16) country_code
        VARCHAR(64) timezone
        VARCHAR(64) complex_id FK
    }
    competitors {
        VARCHAR(64) competitor_id PK
        VARCHAR(256) name
        VARCHAR(128) country
        VARCHAR(16) country_code
    }
    competitor_rankings {
        SERIAL ranking_id PK
        INT rank
        INT movement
        INT points
        INT competitions_played
        VARCHAR(64) competitor_id FK
        VARCHAR(16) tour
    }
```

**Hierarchy note:** `competitions.parent_id` is retained as a nullable logical upstream reference. It is not an enforced self-referential foreign key because 6,095 of the parent IDs in this feed refer to upstream series absent from the supplied competitions response. Category, venue-complex and ranking-competitor relationships remain enforced.

### 7.1. Database Record Reconciliation
Exact reconciliation between processed CSV feeds and PostgreSQL storage:

| Table | CSV Record Count | Database Row Count | Match Status | Constraints & Integrity |
|---|:---:|:---:|:---:|---|
| `categories` | 18 | 18 | **MATCHED** | PK: `category_id` |
| `competitions` | 6,743 | 6,743 | **MATCHED** | PK: `competition_id`, FK: `category_id` |
| `complexes` | 789 | 789 | **MATCHED** | PK: `complex_id` |
| `venues` | 4,196 | 4,196 | **MATCHED** | PK: `venue_id`, FK: `complex_id` |
| `competitors` | 1,000 | 1,000 | **MATCHED** | PK: `competitor_id` |
| `competitor_rankings` | 1,000 | 1,000 | **MATCHED** | PK: `ranking_id`, FK: `competitor_id` |
| **Total Rows** | **13,746** | **13,746** | **100% MATCH** | Zero duplicate keys, zero orphaned child rows |

### 7.2. Indexing Strategy
To ensure instantaneous dashboard responsiveness, specialized B-Tree indexes were created in `sql/03_create_indexes.sql`:
- `idx_competitions_category_id`: Fast filtering by tournament circuit.
- `idx_competitions_type_gender`: Composite index accelerating singles vs. doubles and gender cross-tabulations.
- `idx_venues_complex_id`: Optimizes facility court aggregations.
- `idx_venues_country_code`: Speeds geographic footprint queries.
- `idx_rankings_tour_rank`: Composite index powering leaderboard slicing (`tour = 'ATP'` / `'WTA'`) and order clauses.

---

## 8. SQL Analytics & Query Taxonomy

The analytical engine comprises 32 validated SQL queries (`sql/05_analytics_queries.sql`), classified into four business intelligence domains:

### 8.1. Domain Breakdown
1. **Competition Analytics (10 Queries: Q01–Q07, Q21–Q23)**:
   Analyzes tournament counts across 18 circuit categories, format divisions (3,669 singles, 3,056 doubles, 12 mixed-doubles, and 6 mixed events), parent-child series structures, and gender allocations.
2. **Complex & Venue Analytics (10 Queries: Q08–Q14, Q24–Q26)**:
   Assesses physical court capacity across 789 complexes, identifies multi-court venues (601 complexes hold $\ge 2$ courts), profiles timezone density, and audits zero-court registered facilities (161 complexes).
3. **Player & Demographic Analytics (5 Queries: Q15, Q18, Q19, Q27, Q28)**:
   Examines demographic concentrations across 1,000 ranked doubles competitors, evaluates 79 represented sovereign nations, and audits the 48 neutral athletes.
4. **Ranking & Leaderboard Analytics (7 Queries: Q16, Q17, Q20, Q29–Q32)**:
   Delivers official ATP/WTA leaderboards, preserves ranking ties (e.g. Harri Heliovaara and Henry Patten sharing ATP World #1 at 8,330 points), analyzes ranking velocity (395 climbers, 380 droppers, 225 steady), and benchmarks tour statistical distributions.

### 8.2. Performance Benchmarking
The repository includes historical PostgreSQL `EXPLAIN ANALYZE` profiles for 30 unchanged queries and fresh Q03/Q05 results. On 2026-11-28, using PostgreSQL 16.16 on Windows, Q03 measured 6.568 ms median execution (0.066 ms planning; 3,056 rows) and Q05 measured 20.251 ms median execution (0.324 ms planning; 6,096 rows). The older 30 profiles were collected on PostgreSQL 16.15 / Ubuntu WSL2, so the report intentionally avoids a blended 32-query average or direct cross-environment regression comparison. See `docs/analytics/Q03_Q05_BENCHMARK_RESULTS.md`.

---

## 9. Streamlit Dashboard Implementation

### 9.1. Multi-Page Architecture
The frontend is built using Streamlit 1.35+ with a modular structure:
- `app.py`: Platform overview portal, system telemetry, database health indicator, and interactive module launchpad.
- `pages/1_Overview.py`: Executive intelligence briefing, global tournament volume, infrastructure reach, and tour parity metrics.
- `pages/2_Competition_Analytics.py`: Tournament catalog explorer with category/gender filters, circuit volume treemaps, and parent hierarchy audit.
- `pages/3_Venue_Analytics.py`: Geographic court distribution choropleth, court capacity ranking, and facilities audit.
- `pages/4_Player_Analytics.py`: Competitor demographic explorer, national density ranking, and neutral athlete protocol telemetry.
- `pages/5_Ranking_Analytics.py`: ATP/WTA doubles leaderboards, lollipop score visualizers, movement dynamics diverging bars, and empirical point distributions.

### 9.2. Design System & Theme Engine
The application implements the custom **Tennis Intelligence** design system:
- **Dark Mode (Court Night Stadium)**: Deep stadium pitch palette (`#0B0F0E`, `#151D19`), neon tennis ball accent (`#B7E36B`), ATP electric blue (`#38BDF8`), and WTA tournament magenta (`#F43F5E`).
- **Light Mode (Day Grand Slam)**: Clean court palette (`#F8FAFC`, `#FFFFFF`), deep Wimbledon forest green (`#15803D`), crisp slate borders (`#E2E8F0`), and dark slate typography (`#0F172A`).
- **Persistence**: Theme selection is saved in `st.session_state` and synced to `st.query_params["theme"]`, maintaining continuity across page transitions and browser reloads.
- **KPI Card Family**: Specialized components (`render_hero_kpi`, `render_compact_kpi`, `render_comparison_kpi`, `render_distribution_kpi`, `render_status_kpi`) featuring proportional progress bars and micro-eyebrows.

---

## 10. Testing, Validation & Quality Assurance

### 10.1. Automated Test Suite Results
Testing is managed through `pytest`. The project team supplied a Windows PowerShell run dated 2026-11-28:

```text
python -m pytest -q
89 passed in 10.76s
```

The focused chart regression suite was also run locally:

```text
python -m pytest tests/test_competition_charts.py -q
4 passed in 3.69s
```

The 4-test command is a targeted subset/regression run and is not added to the 89-test total. Earlier design reports contain historical results for the 85-test version of the suite; those are retained as historical snapshots only.

### 10.2. Database Offline Resilience Test
The application was subjected to simulated database service failure:
- When PostgreSQL is disconnected, `check_database_status()` safely intercepts the exception.
- The dashboard immediately renders an alert banner:
  > `⚠️ Database Connection Offline: Unable to connect to PostgreSQL tennis_analytics database.`
  > `Please ensure the database service is running on 127.0.0.1:5432.`
- No Python tracebacks, unhandled crashes, or white-screen errors occur.

---

### 10.3. Latest Local Runtime Verification (2026-11-28)

| Component | Latest local result | Scope / limitation |
|---|---|---|
| PostgreSQL integrity | PASSED; CSV and database counts matched at 13,746 rows; zero duplicate primary keys | Verified with `scripts/verify_database.py` on the project laptop |
| SportRadar authentication | HTTP 200 / successful authentication | `python main.py --test` checked the competitions endpoint only; this does not prove that all three collectors were freshly run |
| Streamlit application | Project team reported all five analytics pages opened without errors | Manual local browser check; no claim of an independently repeated remote browser test |
| Test suite | 89 passed in 10.76s | Local Windows PowerShell result supplied by the project team |

The Developer Portal showed the Tennis API trial active through **December 28, 2026** on the date of the screenshot. API credentials are intentionally omitted from this report. The current API smoke test did not re-ingest the 13,746-row dataset; those records remain the previously collected CSV/PostgreSQL snapshot.

## 11. Analytical Results & Domain Insights

Key sports business findings revealed by the analytical SQL queries:

1. **Tournament Volume Skew**:
   The ITF circuit dominates tournament volume: **ITF Men (2,198 competitions, 32.6%)** and **ITF Women (2,032 competitions, 30.1%)** account for over 62% of all global tournaments. The Challenger tour represents 1,073 events (15.9%), while top-tier ATP (225 events, 3.3%) and WTA (261 events, 3.9%) maintain exclusive elite schedules.
2. **Global Venue Infrastructure Density**:
   Tennis court infrastructure is heavily concentrated: The **United States (713 courts)**, **Italy (306 courts)**, **France (278 courts)**, **China (243 courts)**, and **Spain (221 courts)** host 42% of all registered courts globally.
3. **Court Capacity per Facility**:
   While the global average is **5.32 courts per complex**, capacity varies significantly. 601 complexes operate as multi-court venues (e.g., National Tennis Center with 75 courts), whereas 161 registered complexes have 0 mapped courts in the active feed (indicating private clubs or non-court administrative entities).
4. **Tour Demographic Parity**:
   The doubles ranking snapshot reflects synchronized gender parity: **500 ATP competitors** and **500 WTA competitors**. The USA represents the largest athlete contingent (**112 players**, 11.2%), followed by France (50 players) and Great Britain (47 players).
5. **Neutral Athlete Distribution**:
   **48 athletes (4.8% of the doubles roster)** compete under the neutral flag protocol, holding a combined 31,747 ranking points.
6. **Ranking Points Dispersion & Tour Asymmetry**:
   WTA doubles competitors exhibit higher points concentration at the top:
   - **WTA Total Points**: 370,623 (Mean: 741.2, Median: 306.5, Max: 11,960 points by Katerina Siniakova).
   - **ATP Total Points**: 345,824 (Mean: 691.6, Median: 285.0, Max: 8,330 points shared by Harri Heliovaara and Henry Patten).

---

## 12. Technical Challenges & Engineering Solutions

| # | Technical Challenge | Root Cause | Engineering Solution |
|---|---|---|---|
| **1** | **API Rate Throttling & 429 Errors** | Trial API quota permits only 1 request/second. Concurrent calls caused immediate HTTP 429 rejections. | Implemented token-bucket throttling (`min_interval_seconds=1.1`) and exponential backoff retry algorithms in `api_client.py`. |
| **2** | **External Parent References (6,095 Rows)** | In `competitions`, child tournaments reference parent series IDs outside the current regional batch feed. Enforcing strict SQL FK constraints caused load failures. | Modeled `parent_id` as a nullable logical upstream reference without an enforced self-referential foreign key; this preserves the 6,095 external series IDs and allows fresh-feed inserts. |
| **3** | **CommonMark Code Box Bleedout** | In Streamlit's `st.markdown(..., unsafe_allow_html=True)`, blank lines (`\n\n`) within HTML strings caused CommonMark to terminate the HTML block and render subsequent lines as white code boxes. | Implemented `_render_html()` in `kpi_cards.py`, which strips newlines and joins lines into continuous strings, preventing markdown block parsing errors. |
| **4** | **F-String CSS Brace Collision** | CSS selectors in Python multiline f-strings (`f"""..."""`) caused Python to evaluate CSS blocks (`{ color: #fff; }`) as expressions, throwing `NameError: name 'color' is not defined`. | Escaped all literal CSS block braces to `{{` and `}}` while preserving single braces for dynamic Python token interpolation. |
| **5** | **Ranking Tie Parity Loss** | Standard SQL `ROW_NUMBER()` or default pandas indexing assigned arbitrary consecutive ranks, violating tennis rules where tied players share identical ranks. | Employed SQL `RANK() OVER (ORDER BY points DESC)` in Q29, Q30, and Q32, ensuring tied athletes (e.g. World #1 doubles teams) preserve identical ranking integers. |

---

## 13. System Limitations

1. **Snapshot Data Scope**: The data warehouse reflects a single point-in-time weekly snapshot. Longitudinal trend analysis over multiple years is not supported without historical time-series backfills.
2. **Doubles Tour Focus**: Detailed rankings telemetry is currently constrained to the ATP/WTA Doubles circuits as provided by the trial tier endpoint.
3. **Upstream Parent Metadata**: 6,095 tournaments have parent IDs referring to master tournament series not included in the single-endpoint competition feed.
4. **Geographic Coordinates**: Venue records provide city, country, and timezone, but lack explicit latitude and longitude coordinates; map visualizations utilize ISO-3166 alpha-3 country choropleths rather than point-radius pins.

---

## 14. Future Engineering Improvements

1. **Automated Pipeline Orchestration**: Integrate Apache Airflow or Prefect to run scheduled weekly cron workflows for rankings updates.
2. **Singles Circuit Ingestion**: Expand ingestion to include ATP/WTA Singles rankings and live match event feeds upon acquiring production API access.
3. **Venue Geocoding Service**: Implement an asynchronous geocoding worker (e.g. OpenStreetMap Nominatim) to resolve exact coordinates for venue pins and travel distance calculations.
4. **Predictive Modeling**: Train machine learning regressors to forecast tournament ranking points progression based on historical match outcomes.

---

## 15. Conclusion

The **Tennis Intelligence Platform** implements the internship brief’s four deliverables: a populated SQL database, API extraction scripts, an interactive Streamlit application, and detailed workflow/schema/query documentation. On 2026-11-28 the project team reported 89/89 automated tests passing, a successful HTTP 200 SportRadar competitions-endpoint smoke test, a passed PostgreSQL integrity check, and all five analytics pages working locally.

Before final external submission, confirm credential hygiene, review the final ZIP on a clean machine, and publish the code/documentation to the team’s GitHub repository. API keys and database passwords must never be committed. The Q03/Q05 SQL benchmarks have been refreshed and documented.
