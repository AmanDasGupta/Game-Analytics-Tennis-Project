# Phase 2: PostgreSQL Database Design, Ingestion & Audit Report

**Project**: Game Analytics – Unlocking Tennis Data with SportRadar API  
**Phase**: Phase 2 – PostgreSQL Relational Database Design, Ingestion & Integrity Verification  
**Audit Date**: 2026-11-22  
**Database Technology**: PostgreSQL 16.15 / psycopg 3.3.9  
**Database Name**: `tennis_analytics`  
**Lead Architect & Engineer**: Senior PostgreSQL Database Architect & Python Data Engineer  

---

## 1. Executive Summary & Verification Scorecard

Phase 2 of the internship project has been completed and verified. A normalized PostgreSQL relational database (`tennis_analytics`) was created, the schema was deployed with relational integrity constraints and performance indexes, all six Phase 1 CSV datasets were imported idempotently, and an integrity audit verified that 100% of the source data (13,746 records) was imported with zero data loss and zero primary key duplicates.

### Phase 2 Verification Scorecard

| Milestone / Requirement | Target / Standard | Actual Result | Status |
| :--- | :--- | :--- | :--- |
| **PostgreSQL Server Status** | PostgreSQL 16+ accessible on 5432 | Connected: `PostgreSQL 16.15` | **PASS** |
| **Database Creation** | `tennis_analytics` (UTF-8 encoding) | Created & Verified | **PASS** |
| **Schema Deployment** | Exactly 6 normalized tables (3NF) | 6 tables created with DDL | **PASS** |
| **Primary Key Enforcement** | Strict uniqueness across all 6 tables | 0 duplicate PKs | **PASS** |
| **Foreign Key Enforcement** | Referential integrity with `ON DELETE RESTRICT` | 0 orphaned records on master FKs | **PASS** |
| **Parent Hierarchy Lineage** | Preserve parent IDs and audit external references | 647 roots, 6,095 external references preserved, and 1 valid local parent-child link; no enforced self-FK | **PASS** |
| **Rankings Uniqueness** | `UNIQUE (competitor_id, tour, year, week)` | 0 duplicate snapshots | **PASS** |
| **Row Count Reconciliation** | Match all 13,746 source CSV rows | 13,746 / 13,746 rows matched | **PASS** |
| **Null Value Preservation** | 48 neutral competitors with NULL code | 48 NULLs preserved (zero fabricated) | **PASS** |
| **Idempotent Ingestion** | Safe re-execution without duplicates | Re-run verified (0 rows added) | **PASS** |
| **Analytical Queries Suite** | 20 mandatory internship SQL queries | 20/20 queries executed successfully | **PASS** |
| **Test Suite Coverage** | Unit & integration tests for Phase 1 & 2 | 32/32 tests passed (0 failures) | **PASS** |
| **Documentation & Artifacts** | ER diagram, Schema doc, Data dictionary | Created in `docs/database/` | **PASS** |

---

## 2. PostgreSQL Environment & Connectivity

- **Database Engine**: PostgreSQL 16.15 (Ubuntu 16.15-0ubuntu0.24.04.1 on x86_64, 64-bit)
- **Driver**: `psycopg` 3.3.9 (psycopg-binary 3.3.9)
- **Host / Port**: `127.0.0.1:5432`
- **Target Database**: `tennis_analytics`
- **Encoding**: `UTF8`
- **Collate / Ctype**: `C.UTF-8`

---

## 3. Relational Database Schema & Architecture

The database implements a normalized Third Normal Form (3NF) architecture across six core relational tables:

```
[categories] (1) ────< [competitions] (N)
                              parent_id: logical upstream reference
                              (may point outside this feed)
[complexes]  (1) ────< [venues] (N)

[competitors] (1) ────< [competitor_rankings] (N)
```

### Table Definitions & Specifications

1. **`categories`**:
   - `category_id VARCHAR(50) PRIMARY KEY`
   - `category_name VARCHAR(100) NOT NULL`
2. **`competitions`**:
   - `competition_id VARCHAR(50) PRIMARY KEY`
   - `competition_name VARCHAR(100) NOT NULL`
   - `parent_id VARCHAR(50) NULL` (Nullable logical reference to a parent tournament/series; referenced series may be outside this feed)
   - `type VARCHAR(30) NOT NULL`
   - `gender VARCHAR(20) NOT NULL`
   - `category_id VARCHAR(50) NOT NULL REFERENCES categories(category_id) ON DELETE RESTRICT`
   - `parent_id` is retained as a nullable logical reference to upstream series IDs. No self-referencing FK is created because 6,095 parent IDs are outside this single competitions feed; PostgreSQL `NOT VALID` would still enforce new inserts.
3. **`complexes`**:
   - `complex_id VARCHAR(50) PRIMARY KEY`
   - `complex_name VARCHAR(100) NOT NULL`
4. **`venues`**:
   - `venue_id VARCHAR(50) PRIMARY KEY`
   - `venue_name VARCHAR(100) NOT NULL`
   - `city_name VARCHAR(100) NOT NULL`
   - `country_name VARCHAR(100) NOT NULL`
   - `country_code CHAR(3) NOT NULL`
   - `timezone VARCHAR(100) NOT NULL`
   - `complex_id VARCHAR(50) NOT NULL REFERENCES complexes(complex_id) ON DELETE RESTRICT`
5. **`competitors`**:
   - `competitor_id VARCHAR(50) PRIMARY KEY`
   - `name VARCHAR(100) NOT NULL`
   - `country VARCHAR(100) NOT NULL`
   - `country_code CHAR(3) NULL` (Preserves legitimate NULLs for Neutral competitors)
   - `abbreviation VARCHAR(20) NOT NULL`
6. **`competitor_rankings`**:
   - `rank_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY`
   - `competitor_id VARCHAR(50) NOT NULL REFERENCES competitors(competitor_id) ON DELETE RESTRICT`
   - `rank INTEGER NOT NULL CHECK (rank > 0)`
   - `movement INTEGER NOT NULL` (Supports positive, zero, and negative values)
   - `points INTEGER NOT NULL CHECK (points >= 0)`
   - `competitions_played INTEGER NOT NULL CHECK (competitions_played >= 0)`
   - `tour VARCHAR(10) NOT NULL`
   - `gender VARCHAR(20) NOT NULL`
   - `year INTEGER NOT NULL CHECK (year >= 1900 AND year <= 2100)`
   - `week INTEGER NOT NULL CHECK (week >= 1 AND week <= 53)`
   - `collected_at TIMESTAMPTZ NOT NULL DEFAULT NOW()`
   - `CONSTRAINT uq_competitor_rankings_snapshot UNIQUE (competitor_id, tour, year, week)`

---

## 4. Ingestion Results & Exact Row Count Reconciliation

The ingestion pipeline (`src/database/ingestion.py`) loaded the six datasets in strict foreign key dependency order using transactional batch upserts (`ON CONFLICT DO UPDATE`).

### Row Count Reconciliation Table

| Table Name | Source CSV File | Source CSV Rows | Ingested DB Rows | Match Status | Discarded Rows |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`categories`** | `data/processed/categories.csv` | **18** | **18** | **MATCHED** | 0 |
| **`competitions`** | `data/processed/competitions.csv` | **6,743** | **6,743** | **MATCHED** | 0 |
| **`complexes`** | `data/processed/complexes.csv` | **789** | **789** | **MATCHED** | 0 |
| **`venues`** | `data/processed/venues.csv` | **4,196** | **4,196** | **MATCHED** | 0 |
| **`competitors`** | `data/processed/competitors.csv` | **1,000** | **1,000** | **MATCHED** | 0 |
| **`competitor_rankings`** | `data/processed/competitor_rankings.csv` | **1,000** | **1,000** | **MATCHED** | 0 |
| **Total Ingested Records**| **Across All 6 Tables** | **13,746** | **13,746** | **MATCHED** | **0** |

### Ingestion Performance & Idempotency
- **Initial Load Time**: 3.12 seconds for all 13,746 rows.
- **Idempotent Reload Test**: Executing `python scripts/load_data.py --all` a second time updated existing records in place and added **0 duplicate rows**, maintaining the exact total of 13,746 records.

---

## 5. Database Integrity & Invariant Audits

Executing `python scripts/verify_database.py` confirmed:

### 1. Primary Key Uniqueness
- `categories.category_id`: 0 duplicates
- `competitions.competition_id`: 0 duplicates
- `complexes.complex_id`: 0 duplicates
- `venues.venue_id`: 0 duplicates
- `competitors.competitor_id`: 0 duplicates
- `competitor_rankings.rank_id`: 0 duplicates

### 2. Referential Integrity
- `competitions.category_id` $\rightarrow$ `categories.category_id`: **0 orphaned records** (100% integrity).
- `venues.complex_id` $\rightarrow$ `complexes.complex_id`: **0 orphaned records** (100% integrity).
- `competitor_rankings.competitor_id` $\rightarrow$ `competitors.competitor_id`: **0 orphaned records** (100% integrity).

### 3. Parent Competition Hierarchy Audit
- Competitions with `parent_id = NULL`: **647 root competitions** (e.g., Grand Slams, master events).
- Competitions with self-referencing internal parent: **1 competition**.
- Competitions referencing upstream master series IDs: **6,095 competitions**.
- *Audit Conclusion*: Accurately reflects Sportradar's API architecture where sub-tournaments can reference master series IDs outside the current single feed. The `parent_id` values are preserved as logical references; no artificial parent records were invented, and no records were discarded. Category, venue-complex, and ranking-competitor foreign keys remain enforced.

### 4. Neutral Competitors NULL Country Code Preservation
- Total competitors with `country = 'Neutral'`: **48**.
- Total competitors with `country_code IS NULL`: **48**.
- *Audit Conclusion*: Legitimate NULL values preserved with 100% fidelity.

### 5. Ranking Distribution & Snapshot Uniqueness
- Duplicate `(competitor_id, tour, year, week)` snapshots: **0**.
- **ATP Tour (men)**: 500 ranking records (ranks 1 to 500).
- **WTA Tour (women)**: 500 ranking records (ranks 1 to 500).

---

## 6. Analytical SQL Queries Verification

All 20 required internship queries in `sql/05_analytics_queries.sql` were executed against `tennis_analytics`:

### Section A: Competition Queries
| Query | Goal | Result Summary |
| :--- | :--- | :--- |
| **Q1** | List competitions with category names | 6,743 competitions paired with circuit names. |
| **Q2** | Count competitions in each category | Top: `ITF Men` (2,198), `ITF Women` (2,032), `Challenger` (1,073), `UTR Men` (327). |
| **Q3** | Find all doubles competitions | 3,056 competitions where `type = 'doubles'`; 12 `mixed_doubles` records and 6 `mixed` records are reported as separate formats. |
| **Q4** | Get competitions belonging to ITF Men | 2,198 tournaments identified. |
| **Q5** | Parent competitions and sub-competitions | Identified parent-child relationships within the dataset. |
| **Q6** | Analyze competition types by category | 32 distinct category/type breakdown aggregates. |
| **Q7** | List top-level competitions | 647 root events identified with `parent_id IS NULL`. |

### Section B: Venue Queries
| Query | Goal | Result Summary |
| :--- | :--- | :--- |
| **Q8** | List venues with complex names | 4,196 courts paired with parent facilities. |
| **Q9** | Count venues in each complex | Top: `National Tennis Center` (75 courts), `USTA Billie Jean King NTC` (33 courts). |
| **Q10** | Find venues in Chile | 65 courts identified across Chile complexes (e.g., Santiago Nacional). |
| **Q11** | List venues and timezones | 4,196 courts mapped across global IANA timezones. |
| **Q12** | Complexes with multiple venues | 601 complexes house more than 1 court. |
| **Q13** | Venues grouped by country | 79 countries represented; Top: USA (713 courts), Italy (306), France (278), China (243), Spain (221). |
| **Q14** | Venues for Estadio de La Cartuja | 2 courts identified (Centre Court, Court One). |

### Section C: Ranking Queries
| Query | Goal | Result Summary |
| :--- | :--- | :--- |
| **Q15** | Competitors with rank and points | 1,000 ranked doubles players retrieved with accumulated points. |
| **Q16** | Top five competitors per tour | 10 players retrieved (Top 5 ATP men + Top 5 WTA women). |
| **Q17** | Competitors with no rank movement | 225 competitors with `movement = 0`. |
| **Q18** | Total competitor points for Croatia | 9 ranked doubles players, 11,693 total points (avg 1,299.22 pts). |
| **Q19** | Count competitors per country | Top: USA (112 players; 87,460 pts), France (50; 42,060 pts), Japan (50; 21,705 pts), Neutral (48; 31,747 pts), Great Britain (47; 43,309 pts). |
| **Q20** | Highest points in current snapshot | Tied rank 1 players identified for ATP and WTA. |

---

## 7. Testing Suite Verification

Running `pytest -v`:
- **Result**: `32 passed in 2.65s` (0 failures, 0 warnings).
- **Phase 1 Tests**: 21 tests covering API client, rate limiter, error retries, and data processing.
- **Phase 2 Tests**: 11 tests covering PostgreSQL connectivity, table creation, PK uniqueness, FK referential integrity, transaction rollback, and idempotent ingestion.

---

## 8. CLI Commands to Reproduce Phase 2

```bash
# 1. Run database setup and create tables/indexes
python scripts/setup_database.py

# 2. Ingest all 6 datasets into PostgreSQL
python scripts/load_data.py --all

# 3. Or ingest an individual table
python scripts/load_data.py --table categories

# 4. Verify database counts, keys, constraints, and run sample queries
python scripts/verify_database.py

# 5. Run complete test suite (Phase 1 & Phase 2)
pytest -v
```

---

## 9. Final Phase 2 Conclusion & Sign-Off

```
================================================================================
AUDIT VERDICT: PHASE 2 IS FULLY COMPLETE, VERIFIED, AND PRODUCTION READY.
STATUS: READY FOR PHASE 3 — SQL ANALYTICS & VISUALIZATION DASHBOARD.
================================================================================
- PostgreSQL database 'tennis_analytics' is live and operational.
- 6 normalized tables created with primary keys, enforced master-table foreign keys, and check constraints; `competitions.parent_id` is a nullable logical upstream reference rather than an enforced self-FK.
- 13,746 total records successfully ingested with zero loss and zero duplicate PKs.
- 20 analytical internship queries tested and verified.
- Comprehensive ER diagram, Database Schema, and Data Dictionary created.
- 32/32 tests pass cleanly.
================================================================================
```


---

## 10. Updated Local Verification Note (2026-11-28)

The final project ZIP was extracted into a separate Windows project folder and connected to the existing local `tennis_analytics` database using a local `.env` file. The project team ran `python scripts/verify_database.py`; the result was **Integrity Status: PASSED**, with all six CSV/database row counts matched at **13,746** total rows and **zero duplicate primary keys**. The report also lists 6,095 external competition parent references; these are intentionally not enforced as self-FK violations.

This note records a local verification run. It does not replace the historical Phase 2 design/ingestion audit or imply that a fresh database was rebuilt during the final UI check.
