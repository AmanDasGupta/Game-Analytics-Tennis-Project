# Game Analytics – Unlocking Tennis Data with SportRadar API

[![Python 3.10+](https://img.shields.io/badge/python-3.10%20%7C%203.13-blue.svg)](https://www.python.org/)
[![PostgreSQL 16](https://img.shields.io/badge/PostgreSQL-16.x-336791.svg)](https://www.postgresql.org/)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.35+-FF4B4B.svg)](https://streamlit.io/)
[![Plotly](https://img.shields.io/badge/Plotly-5.18+-3F4F75.svg)](https://plotly.com/)
[![Tests](https://img.shields.io/badge/pytest-89%20passed-brightgreen.svg)](tests/)
[![Security](https://img.shields.io/badge/security-sanitized-success.svg)](docs/final/SECURITY_AUDIT.md)

Production-grade, modular Python data engineering pipeline, normalized PostgreSQL 16 analytics warehouse, and interactive multi-theme **Tennis Intelligence Platform** integrating with the official **Sportradar Tennis API v3**.

---

## Internship Major Group Project Team

This is a collaborative four-member internship major project.

1. **Anshu Bharti**
2. **Aman Das Gupta**
3. **Mrityunjay Prasad Chaurasia**
4. **Rohit Sharma**

The Streamlit landing page includes the project introduction and the same four-member team section.

## 1. Project Overview & Lifecycle

This repository represents the completed end-to-end data engineering and visual analytics internship project:

1. **Phase 1: API Integration & Data Engineering**
   - Authenticated with Sportradar Tennis API v3 using trial tier credentials with proactive rate limiting (`1.1s` request intervals).
   - Ingested three foundational feeds: **Competitions**, **Complexes & Venues**, and **Doubles Rankings**.
   - Preserved verbatim JSON payloads in `data/raw/` and normalized nested structures into clean CSVs in `data/processed/`.
   - Reconciled **13,746 total records** across 6 relational datasets with zero data fabrication or loss.

2. **Phase 2: PostgreSQL Relational Database Design & Ingestion**
   - Deployed a Third Normal Form (3NF) relational schema on **PostgreSQL 16** (`tennis_analytics`).
   - Implemented automated migrations, enforced master-table foreign keys, and 10 B-Tree performance indexes. `competitions.parent_id` is preserved as a nullable logical upstream reference (not a self-FK) because 6,095 referenced parent series IDs are outside this feed.
   - Preserved authentic domain realities: 48 Neutral competitors with SQL `NULL` country codes, 6,095 external parent-series references and one valid local parent-child link.
   - Guaranteed idempotent transactional loading via `psycopg 3`.

3. **Phase 3: SQL Analytics Suite (32 Queries)**
   - Architected, benchmarked, and documented **32 production SQL queries** (Q01–Q32) spanning:
     - **Competition Analytics (10 queries)**: Q01–Q07, Q21–Q23
     - **Complex & Venue Analytics (10 queries)**: Q08–Q14, Q24–Q26
     - **Player & Demographic Analytics (5 queries)**: Q15, Q18–Q19, Q27–Q28
     - **Ranking & Leaderboard Analytics (7 queries)**: Q16–Q17, Q20, Q29–Q32
   - Maintains a 32-query analytics suite. Historical `EXPLAIN ANALYZE` profiles for 30 queries and fresh Q03/Q05 timings are documented in `docs/analytics/SQL_VALIDATION_REPORT.md` and `docs/analytics/Q03_Q05_BENCHMARK_RESULTS.md`.

4. **Phase 4 & 4.1: Streamlit Dashboard & UI/UX Transformation**
   - Built a multi-page sports analytics platform ("**Tennis Intelligence**").
   - Integrated bespoke **Dark Mode** (Court Night: `#0B0F0E`, `#151D19`) and **Light Mode** (Day Grand Slam: `#F8FAFC`, `#FFFFFF`) toggles.
   - Engineered advanced Plotly visualizations: Treemaps, lollipop charts, geographic choropleths, and empirical histograms.
   - Built a specialized KPI component family (`Hero`, `Compact`, `Comparison`, `Distribution`, `Status`).
   - Eliminated CommonMark code box breakout and f-string CSS collisions.

5. **Phase 5: Final Project Audit, Security Verification & Packaging**
   - Comprehensive security audit confirming **zero committed secrets, API keys, or passwords**.
   - Reproducible installation test verifying clean execution across all modules.
   - Complete academic/engineering report (`docs/final/FINAL_PROJECT_REPORT.md`) covering the project workflow, schema, SQL, dashboard, tests, challenges and findings.
   - Latest local Windows run reported **89/89 pytest tests passed in 10.76 seconds** on 2026-11-28 (see `docs/final/FINAL_VERIFICATION_ADDENDUM.md`).

---

## 2. Architecture & Data Flow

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

## 3. Technology Stack

| Component | Technology | Version | Purpose |
| :--- | :--- | :--- | :--- |
| **Runtime** | Python | `3.10+` / `3.13` | Core programming language |
| **Relational Database** | PostgreSQL | `16.x` | Analytical relational data warehouse |
| **Database Driver** | `psycopg` (binary) | `3.1+` | High-performance Python-PostgreSQL adapter |
| **Interactive Dashboard**| Streamlit | `1.35+` | Multi-page web analytics application |
| **Data Visualization** | Plotly | `5.18+` | Interactive treemaps, choropleths, lollipops |
| **Data Processing** | `pandas` | `2.0+` | Relational transformation & CSV normalization |
| **HTTP Networking** | `requests` | `2.31+` | Throttled API ingestion with exponential backoff |
| **Configuration** | `python-dotenv` | `1.0+` | Secure environment variable isolation |
| **Testing Framework** | `pytest` | `8.0+` | Unit, integration & database testing suite |
| **E2E UI Testing** | `playwright` | `1.40+` | Headless visual testing & screenshot automation |

---

## 4. Visual Walkthrough & Screenshots

The platform supports seamless runtime toggling between **Dark Mode (Court Night)** and **Light Mode (Day Grand Slam)**:

### Landing Portal (`app.py`)
| Dark Mode | Light Mode |
|---|---|
| ![Portal Dark](docs/final/screenshots/00_portal_dark.png) | ![Portal Light](docs/final/screenshots/00_portal_light.png) |

### Executive Overview (`pages/1_Overview.py`)
| Dark Mode | Light Mode |
|---|---|
| ![Overview Dark](docs/final/screenshots/01_overview_dark.png) | ![Overview Light](docs/final/screenshots/01_overview_light.png) |

### Competition Analytics (`pages/2_Competition_Analytics.py`)
| Dark Mode | Light Mode |
|---|---|
| ![Competition Dark](docs/final/screenshots/02_competition_dark.png) | ![Competition Light](docs/final/screenshots/02_competition_light.png) |

### Venue & Complex Analytics (`pages/3_Venue_Analytics.py`)
| Dark Mode | Light Mode |
|---|---|
| ![Venue Dark](docs/final/screenshots/03_venue_dark.png) | ![Venue Light](docs/final/screenshots/03_venue_light.png) |

### Player & Demographic Analytics (`pages/4_Player_Analytics.py`)
| Dark Mode | Light Mode |
|---|---|
| ![Player Dark](docs/final/screenshots/04_player_dark.png) | ![Player Light](docs/final/screenshots/04_player_light.png) |

### Doubles Ranking & Leaderboard Analytics (`pages/5_Ranking_Analytics.py`)
| Dark Mode | Light Mode |
|---|---|
| ![Ranking Dark](docs/final/screenshots/05_ranking_dark.png) | ![Ranking Light](docs/final/screenshots/05_ranking_light.png) |

---

## 5. Quickstart & Installation Guide

### Prerequisites
- **Python**: Version `3.10` or higher (`3.13` recommended).
- **PostgreSQL**: Version `16.x` installed and active on `localhost:5432`.
- **Git**: Installed for version control.

### Step 1: Clone Repository & Enter Directory
```bash
git clone <repository-url>
cd sportradar
```

### Step 2: Create & Activate Virtual Environment
```bash
# Windows (PowerShell)
python -m venv venv
.\venv\Scripts\Activate.ps1

# Linux / macOS
python3 -m venv venv
source venv/bin/activate
```

### Step 3: Install Dependencies
```bash
pip install -r requirements.txt
```

### Step 4: Configure Environment Variables
Copy `.env.example` to create your local `.env`:
```bash
cp .env.example .env
```
Populate `.env` with your credentials:
```ini
# SportRadar Tennis API Configuration
SPORTRADAR_API_KEY=your_actual_key_here
SPORTRADAR_ACCESS_LEVEL=trial
SPORTRADAR_API_VERSION=v3
SPORTRADAR_LANGUAGE=en
SPORTRADAR_FORMAT=json
SPORTRADAR_BASE_URL=https://api.sportradar.com/tennis

# PostgreSQL Database Configuration
DB_HOST=localhost
DB_PORT=5432
DB_NAME=tennis_analytics
DB_USER=postgres
DB_PASSWORD=your_postgres_password
```

### Step 5: Initialize Database & Load Data
Run the automated database setup and CSV ingestion scripts:
```bash
# 1. Create database 'tennis_analytics', tables, and indexes
python scripts/setup_database.py

# 2. Ingest pre-processed verified CSV datasets (13,746 rows)
python scripts/load_data.py --all

# 3. Verify database integrity
python scripts/verify_database.py
```

### Step 6: Launch Streamlit Platform
```bash
streamlit run app.py
```
Open `http://localhost:8501` in your browser.

---

## 6. Database Schema & Data Integrity

The warehouse enforces a clean 3NF relational schema across 6 tables:

| Table | Primary Key | Foreign Keys | Row Count | Purpose |
|---|---|---|:---:|---|
| `categories` | `category_id` | — | **18** | Circuit categories (ATP, WTA, ITF Men, ITF Women, Challenger, etc.) |
| `competitions` | `competition_id` | `category_id` (enforced); `parent_id` (logical upstream reference, not an FK) | **6,743** | Tournament catalog, parent series, formats, genders |
| `complexes` | `complex_id` | — | **789** | Tennis complex facilities |
| `venues` | `venue_id` | `complex_id` | **4,196** | Individual tennis courts, city, country, timezone |
| `competitors` | `competitor_id` | — | **1,000** | Player master profiles, nationality |
| `competitor_rankings` | `ranking_id` | `competitor_id` | **1,000** | Weekly snapshot points, ranks, movements, tour |
| **Total Rows** | — | — | **13,746** | **100% Reconciled Integrity** |

### Verified Domain Edge Cases
- **Neutral Athletes**: 48 players competing under the neutral flag protocol have `country = 'Neutral'` and `country_code IS NULL` (strictly adhering to ISO 3166 standards without fabricating fictitious country codes).
- **External Parent Tournaments**: 6,095 competitions reference upstream series IDs outside the current batch; preserved via non-blocking relational constraints.
- **50/50 Tour Parity**: Exactly 500 ATP competitors and 500 WTA competitors are captured with 0 ranking snapshot duplicates.

---

## 7. SQL Analytics Summary (32 Queries)

All queries are documented in [docs/analytics/SQL_ANALYTICS_DOCUMENTATION.md](docs/analytics/SQL_ANALYTICS_DOCUMENTATION.md):

- **Competition Analytics (10 Queries)**:
  - `Q01`: Master tournament catalog with categories.
  - `Q02`: Category tournament counts (ITF Men: 2,198; ITF Women: 2,032).
  - `Q03`: Strict doubles competitions (`type = 'doubles'`: 3,056 rows); 12 `mixed_doubles` and 6 `mixed` events are separate formats. Fresh benchmark (2026-11-28): median execution 6.568 ms; median planning 0.066 ms.
  - `Q04`: ITF Men tour segmentation.
  - `Q05`: All competitions with parent IDs, including 6,095 external references and one in-feed parent-child link (6,096 rows total). Fresh benchmark (2026-11-28): median execution 20.251 ms; median planning 0.324 ms. To repeat both measurements locally, run `python scripts/benchmark_pending_sql.py`.
  - `Q06`: Format types across categories.
  - `Q07`: Root tournaments without parents (647 events).
  - `Q21`: Executive tournament summary KPI cluster.
  - `Q22`: Format $\times$ Gender cross-tabulation matrix.
  - `Q23`: Parent series hierarchy structural audit.
- **Complex & Venue Analytics (10 Queries)**:
  - `Q08`: Venues mapped to parent complexes.
  - `Q09`: Court count per complex.
  - `Q10`: Chilean venue infrastructure (65 courts).
  - `Q11`: Global timezone distribution.
  - `Q12`: Multi-court facility audit (601 complexes).
  - `Q13`: Geographic court aggregation by country (USA: 713; ITA: 306).
  - `Q14`: Venue lookup for specific complex (La Cartuja).
  - `Q24`: Global venue infrastructure demographics.
  - `Q25`: Complex court capacity statistics (5.32 avg courts/complex).
  - `Q26`: Zero-court registered facility audit (161 complexes).
- **Player & Demographic Analytics (5 Queries)**:
  - `Q15`: Competitor profiles with rank and points.
  - `Q18`: Croatian athlete total points (9 players, 11,693 pts).
  - `Q19`: Top countries by player count (USA: 112; FRA: 50; GBR: 47).
  - `Q27`: Athlete roster overview & tour parity check.
  - `Q28`: Neutral competitor protocol audit (48 athletes).
- **Ranking & Leaderboard Analytics (7 Queries)**:
  - `Q16`: Top 5 doubles competitors per tour.
  - `Q17`: Competitors with steady ranking movement (225 athletes).
  - `Q20`: Snapshot point peak leaders.
  - `Q29`: Official Top 10 ATP Doubles Leaderboard.
  - `Q30`: Official Top 10 WTA Doubles Leaderboard.
  - `Q31`: Statistical points comparison: ATP vs WTA tours.
  - `Q32`: Ranking tie analysis (preserving identical ranks for ties).

---

## 8. Automated Testing & Verification

Run the full automated test suite via `pytest`:
```bash
pytest -v
```

### Latest Local Test Evidence (2026-11-28)
The project team ran the complete suite on the Windows project environment:

```text
python -m pytest -q
89 passed in 10.76s
```

A focused competition-chart regression run also passed:

```text
python -m pytest tests/test_competition_charts.py -q
4 passed in 3.69s
```

These are local results reported from the project laptop. The historical per-module output from the earlier 85-test suite is retained in prior design reports as historical evidence, not as the latest count.

---

## 8.1. Latest Local Verification (2026-11-28)

The project team recorded the following results from the Windows development laptop:

| Check | Result | Evidence scope |
|---|---|---|
| Full pytest suite | **89 passed in 10.76s** | Local PowerShell run (`python -m pytest -q`) |
| Competition chart regression tests | **4 passed in 3.69s** | Local PowerShell run (`tests/test_competition_charts.py`) |
| PostgreSQL integrity | **PASSED; 13,746 CSV/DB rows matched; 0 duplicate PKs** | Local `scripts/verify_database.py` run |
| SportRadar API authentication | **HTTP 200** | Local `python main.py --test`; competitions endpoint only |
| Q03 / Q05 SQL benchmark | **6.568 ms / 20.251 ms median execution** | Local PostgreSQL 16.16; one warm-up + five measured runs per query |
| Streamlit pages | **All five analytics pages reported working without errors** | Manual check reported by the project team; see verification addendum |

The API check above validates the competitions endpoint only. Complexes and rankings should be tested separately before claiming a fresh end-to-end collection. Q03 and Q05 have fresh median EXPLAIN timings recorded; because the other 30 profiles were collected on a different PostgreSQL build/environment, no blended 32-query average is reported. GitHub publication/push is not represented as completed by this local report.

---

## 9. Comprehensive Documentation Index

All project documentation is organized in `docs/`:

- **Final Reports & Audits (`docs/final/`)**:
  - [Final Comprehensive Project Report](docs/final/FINAL_PROJECT_REPORT.md) — 15-chapter academic/engineering report.
  - [Project Completeness Audit](docs/final/PROJECT_COMPLETENESS_AUDIT.md) — Specification verification matrix.
  - [Root Final Completion Audit](FINAL_COMPLETION_AUDIT.md) — Evidence-based status and remaining submission actions.
  - [Security & Secret Leakage Audit](docs/final/SECURITY_AUDIT.md) — Hygiene, credential scan, and zero-leak verification.
  - [Final Submission Checklist](docs/final/FINAL_SUBMISSION_CHECKLIST.md) — Step-by-step deliverable acceptance.
  - [Final Verification Addendum](docs/final/FINAL_VERIFICATION_ADDENDUM.md) — Latest 89-test, database, API and dashboard evidence.
- **SQL Analytics Documentation (`docs/analytics/`)**:
  - [SQL Analytics Documentation](docs/analytics/SQL_ANALYTICS_DOCUMENTATION.md) — Master catalog of all 32 SQL queries.
  - [SQL Requirements Coverage Matrix](docs/analytics/SQL_REQUIREMENTS_COVERAGE.md) — Query mapping against requirements.
  - [SQL Validation Report](docs/analytics/SQL_VALIDATION_REPORT.md) — EXPLAIN ANALYZE profiling results.
  - [Q03/Q05 Fresh Benchmark Results](docs/analytics/Q03_Q05_BENCHMARK_RESULTS.md) — five measured runs per updated query.
- **Database Modeling (`docs/database/`)**:
  - [Database Schema Specification](docs/database/DATABASE_SCHEMA.md) — 3NF schema specifications and DDL.
  - [Data Dictionary](docs/database/DATA_DICTIONARY.md) — Field attributes and types.
  - [Entity-Relationship Diagram](docs/database/ER_DIAGRAM.md) — Mermaid ER diagram.

---

## 10. Known Limitations & Future Roadmap

1. **Snapshot Data Scope**: Represents a single weekly ranking snapshot. Historical longitudinal trends require multi-week chron ingestion.
2. **Doubles Tour Focus**: Detailed rankings telemetry is currently constrained to doubles competition feeds.
3. **Upstream Parent Metadata**: 6,095 tournaments reference upstream series IDs outside the current batch; modeled as nullable foreign keys.
4. **Coordinate Mapping**: Venue records include country and timezone but lack explicit GPS latitudes/longitudes. Choropleths use ISO 3166 alpha-3 codes.

---

## 11. License & Security Notice

- **License**: Internal Educational & Assessment Use Only.
- **Data Source**: Official Sportradar Tennis API v3.
- **Confidentiality**: All API keys, database credentials, and session secrets are managed via local `.env` and strictly excluded from version control.
