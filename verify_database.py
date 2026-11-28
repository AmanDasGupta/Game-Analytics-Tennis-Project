"""Script to verify database row counts, keys, foreign keys, and integrity constraints.

Usage:
    python scripts/verify_database.py
"""

from __future__ import annotations

import sys
from pathlib import Path

# Add project root to sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.database.database_validator import validate_database_integrity
from src.database.queries import execute_analytics_suite
from src.logger import get_logger, setup_logging

logger = get_logger("verify_database")


def main() -> int:
    setup_logging()
    print("=" * 60)
    print(" TENNIS ANALYTICS - POSTGRESQL INTEGRITY VERIFICATION")
    print("=" * 60)

    try:
        val = validate_database_integrity()
        print(f"Target Database: {val['target_database']}")
        print(f"Integrity Status: {'PASSED' if val['is_valid'] else 'FAILED'}")
        print("-" * 60)
        print("Row Counts Reconciliation (CSV vs Database):")
        for tbl, rec in val["table_reconciliations"].items():
            status_str = "MATCHED" if rec["matched"] else "MISMATCH"
            print(f"  - {tbl:20s}: CSV={rec['csv_rows']:5d} | DB={rec['db_rows']:5d} [{status_str}]")
        print(f"Total Rows: CSV={val['total_csv_rows']} | DB={val['total_db_rows']}")

        print("-" * 60)
        print("Primary Key Uniqueness Audit:")
        for tbl, dups in val["duplicate_pks"].items():
            print(f"  - {tbl:20s}: {dups} duplicates")

        print("-" * 60)
        print("Foreign Key Referential Integrity:")
        for fk_name, count in val["orphaned_foreign_keys"].items():
            print(f"  - {fk_name:28s}: {count} orphaned records")

        print("-" * 60)
        print("Constraint Audits:")
        neutral_tot = val["constraint_checks"].get("neutral_competitors_total", 0)
        neutral_null = val["constraint_checks"].get("neutral_competitors_null_cc", 0)
        dup_rank = val["constraint_checks"].get("duplicate_ranking_snapshots", 0)
        print(f"  - Neutral Competitors (Country=Neutral): {neutral_tot} total, {neutral_null} NULL country_code")
        print(f"  - Duplicate Weekly Ranking Snapshots   : {dup_rank}")

        dist = val["constraint_checks"].get("ranking_distribution", {})
        if dist:
            print("  - Ranking Tour Distribution:")
            for tour, info in dist.items():
                print(f"    * {tour:4s} ({info['gender']:5s}): {info['count']} rankings (ranks {info['min_rank']}-{info['max_rank']})")

        if val["errors"]:
            print("\n[!] ERRORS DETECTED:")
            for err in val["errors"]:
                print(f"  - {err}")

        if val["warnings"]:
            print("\n[*] WARNINGS:")
            for warn in val["warnings"]:
                print(f"  - {warn}")

        print("-" * 60)
        print("Testing Analytical Query Execution:")
        analytics = execute_analytics_suite()
        print(f"  - Top category: {analytics['top_categories'][0]['category_name']} ({analytics['top_categories'][0]['competition_count']} competitions)")
        print(f"  - Complex with most venues: {analytics['complexes_with_multiple_venues'][0]['complex_name']} ({analytics['complexes_with_multiple_venues'][0]['venue_count']} venues)")
        print(f"  - Top doubles players executed: {len(analytics['top_doubles_rankings'])} records retrieved")
        print(f"  - Croatia stats: {analytics['croatia_stats'][0]['competitors']} players, {analytics['croatia_stats'][0]['total_points']} points")

        print("=" * 60)
        if val["is_valid"]:
            print(" ALL DATABASE INTEGRITY CHECKS PASSED")
            print("=" * 60)
            return 0
        else:
            print(" DATABASE INTEGRITY CHECKS FAILED")
            print("=" * 60)
            return 1
    except Exception as e:
        print(f"[ERROR] Database verification failed: {e}")
        logger.exception("Verification error")
        print("=" * 60)
        return 1


if __name__ == "__main__":
    sys.exit(main())
