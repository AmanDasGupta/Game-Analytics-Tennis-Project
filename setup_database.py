"""Script to set up PostgreSQL database, tables, and indexes for Tennis Analytics.

Usage:
    python scripts/setup_database.py
"""

from __future__ import annotations

import sys
from pathlib import Path

# Add project root to sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.database.migrations import run_database_setup
from src.logger import get_logger, setup_logging

logger = get_logger("setup_database")


def main() -> int:
    setup_logging()
    print("=" * 60)
    print(" TENNIS ANALYTICS - POSTGRESQL DATABASE SETUP")
    print("=" * 60)

    try:
        res = run_database_setup()
        print(f"[SUCCESS] Database '{res['database_name']}' is configured.")
        print(f"PostgreSQL Version: {res['server_version']}")
        print(f"Created New DB    : {res['created_new_database']}")
        print(f"Verified Tables   : {', '.join(res['tables_verified'])}")
        print("=" * 60)
        return 0
    except Exception as e:
        print(f"[ERROR] Database setup failed: {e}")
        logger.exception("Database setup error")
        print("=" * 60)
        return 1


if __name__ == "__main__":
    sys.exit(main())
