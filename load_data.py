"""Script to load Phase 1 CSV datasets into PostgreSQL database.

Supports:
    python scripts/load_data.py --all
    python scripts/load_data.py --table categories
    python scripts/load_data.py --table competitions
    python scripts/load_data.py --table complexes
    python scripts/load_data.py --table venues
    python scripts/load_data.py --table competitors
    python scripts/load_data.py --table competitor_rankings
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

# Add project root to sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.database.ingestion import INGESTION_ORDER, ingest_all_datasets, ingest_table
from src.logger import get_logger, setup_logging

logger = get_logger("load_data")


def main() -> int:
    setup_logging()
    parser = argparse.ArgumentParser(
        description="Ingest Phase 1 CSV datasets into PostgreSQL",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument(
        "--all",
        action="store_true",
        help="Ingest all six datasets in foreign key dependency order",
    )
    group.add_argument(
        "--table",
        choices=INGESTION_ORDER,
        help="Ingest a specific table",
    )

    args = parser.parse_args()

    print("=" * 60)
    print(" TENNIS ANALYTICS - DATA INGESTION PIPELINE")
    print("=" * 60)

    try:
        if args.all:
            res = ingest_all_datasets()
            print(f"[SUCCESS] Ingested all datasets. Total rows: {res['total_rows_ingested']}")
            for tbl, stats in res["details"].items():
                print(f"  - {tbl:20s}: {stats['rows_ingested']} rows ingested")
        elif args.table:
            res = ingest_table(args.table)
            print(f"[SUCCESS] Table '{args.table}': {res['rows_ingested']} rows ingested")

        print("=" * 60)
        return 0
    except Exception as e:
        print(f"[FAILED] Data ingestion failed: {e}")
        logger.exception("Ingestion exception")
        print("=" * 60)
        return 1


if __name__ == "__main__":
    sys.exit(main())
