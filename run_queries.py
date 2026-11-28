"""CLI script to execute and benchmark analytical queries against PostgreSQL tennis_analytics database.

Usage:
    python scripts/run_queries.py           # Runs summary analytics showcase
    python scripts/run_queries.py --all     # Audits and benchmarks all 32 queries
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

# Add project root to sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.database.queries import execute_analytics_queries
from scripts.audit_phase3_analytics import audit_all_queries


def main() -> int:
    parser = argparse.ArgumentParser(description="Run analytical queries against tennis_analytics DB.")
    parser.add_argument("--all", action="store_true", help="Audit and benchmark all 32 analytical queries.")
    args = parser.parse_args()

    try:
        if args.all:
            results = audit_all_queries()
            passed = sum(1 for r in results if r["status"] == "PASS")
            failed = sum(1 for r in results if r["status"] == "FAIL")
            print(f"\n[SUMMARY] Total: {len(results)} | Passed: {passed} | Failed: {failed}")
            return 0 if failed == 0 else 1
        else:
            execute_analytics_queries()
            return 0
    except Exception as e:
        print(f"[ERROR] Failed to execute analytical queries: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
