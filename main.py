"""Main CLI entrypoint for SportRadar Tennis Analytics pipeline.

Supports:
- python main.py --test
- python main.py --collect competitions
- python main.py --collect complexes
- python main.py --collect rankings
- python main.py --collect all
- python main.py --validate
"""

from __future__ import annotations

import argparse
import sys
import time
from typing import List

from src.api_client import SportRadarClient
from src.collectors.competitions import run_competitions_collector, validate_competitions
from src.collectors.complexes import run_complexes_collector, validate_complexes
from src.collectors.rankings import run_rankings_collector, validate_rankings
from src.config import Config, mask_api_key
from src.logger import get_logger, setup_logging
from src.utils.validators import ValidationResult

logger = get_logger("main")


def run_test() -> int:
    """Test authentication and endpoint accessibility without downloading all datasets."""
    print("=" * 60)
    print(" SPORT RADAR TENNIS API - CONNECTIVITY & AUTHENTICATION TEST")
    print("=" * 60)
    print(f"API Version   : {Config.API_VERSION}")
    print(f"Access Level  : {Config.ACCESS_LEVEL}")
    print(f"Configured Key: {mask_api_key(Config.API_KEY)}")
    print(f"Base URL      : {Config.BASE_URL}")
    print("-" * 60)

    try:
        client = SportRadarClient()
        result = client.test_connection()
        if result["success"]:
            print(f"[SUCCESS] {result['message']}")
            print(f"HTTP Status: {result['status_code']}")
            print(f"Root keys in test response: {result['sample_keys']}")
            return 0
        else:
            print(f"[FAILURE] {result['message']}")
            print(f"HTTP Status: {result['status_code']}")
            return 1
    except Exception as e:
        print(f"[ERROR] Connectivity test failed with unhandled exception: {e}")
        return 1


def run_collect(target: str) -> int:
    """Execute collection for one or all datasets."""
    print("=" * 60)
    print(f" SPORT RADAR DATA COLLECTION: {target.upper()}")
    print("=" * 60)

    Config.ensure_directories()
    client = SportRadarClient()

    targets: List[str] = []
    if target == "all":
        targets = ["competitions", "complexes", "rankings"]
    else:
        targets = [target]

    overall_success = True

    for i, t in enumerate(targets):
        if i > 0:
            print(f"\n[RATE LIMIT] Sleeping {Config.RATE_LIMIT_DELAY}s between collectors...")
            time.sleep(Config.RATE_LIMIT_DELAY)

        print(f"\n>>> Running collector: {t.upper()} <<<")
        try:
            if t == "competitions":
                res = run_competitions_collector(client)
                print(f"Status: HTTP {res['status_code']}")
                print(f"Competitions extracted: {res['record_count']}")
                print(f"Categories extracted  : {res['categories_count']}")
                print(f"Data valid: {res['validation']['is_valid']}")
            elif t == "complexes":
                res = run_complexes_collector(client)
                print(f"Status: HTTP {res['status_code']}")
                print(f"Complexes extracted: {res['complexes_count']}")
                print(f"Venues extracted   : {res['venues_count']}")
                print(f"Data valid: {res['validation']['is_valid']}")
            elif t == "rankings":
                res = run_rankings_collector(client)
                print(f"Status: HTTP {res['status_code']}")
                print(f"Ranking records extracted: {res['ranking_count']}")
                print(f"Competitors extracted    : {res['competitors_count']}")
                print(f"Data valid: {res['validation']['is_valid']}")
            else:
                print(f"[ERROR] Unknown collection target: {t}")
                overall_success = False
                continue

            print(f"[SUCCESS] Collector '{t}' completed successfully.")

        except Exception as e:
            print(f"[FAILED] Collector '{t}' encountered an error: {e}")
            logger.exception("Error running collector '%s'", t)
            overall_success = False

    print("\n" + "=" * 60)
    if overall_success:
        print(" ALL REQUESTED COLLECTIONS COMPLETED SUCCESSFULLY")
        print("=" * 60)
        return 0
    else:
        print(" ONE OR MORE COLLECTIONS FAILED - CHECK LOGS")
        print("=" * 60)
        return 1


def run_validate_all() -> int:
    """Validate locally saved datasets on disk without calling the API."""
    print("=" * 60)
    print(" OFFLINE DATASET VALIDATION")
    print("=" * 60)

    datasets = [
        ("Competitions & Categories", Config.COMPETITIONS_CSV, Config.CATEGORIES_CSV, validate_competitions),
        ("Complexes & Venues", Config.COMPLEXES_CSV, Config.VENUES_CSV, validate_complexes),
        ("Doubles Rankings & Competitors", Config.COMPETITORS_CSV, Config.COMPETITOR_RANKINGS_CSV, validate_rankings),
    ]

    all_valid = True

    for name, f1, f2, val_func in datasets:
        print(f"\n--- Validating: {name} ---")
        if not f1.exists() or not f2.exists():
            print(f"[SKIPPED] Missing CSV file(s) for {name}. Run collection first.")
            print(f"  Missing: {[str(f) for f in (f1, f2) if not f.exists()]}")
            all_valid = False
            continue

        try:
            val_res: ValidationResult = val_func()
            print(val_res.format_summary())
            if not val_res.is_valid:
                all_valid = False
        except Exception as e:
            print(f"[ERROR] Validation failed with exception: {e}")
            logger.exception("Validation exception for %s", name)
            all_valid = False

    print("\n" + "=" * 60)
    if all_valid:
        print(" ALL VALIDATIONS PASSED")
        print("=" * 60)
        return 0
    else:
        print(" VALIDATION DETECTED ISSUES OR MISSING DATA")
        print("=" * 60)
        return 1


def main() -> None:
    """Parse command line arguments and execute corresponding pipeline tasks."""
    setup_logging()

    parser = argparse.ArgumentParser(
        description="SportRadar Tennis API Data Collection & Processing Pipeline",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument(
        "--test",
        action="store_true",
        help="Test authentication and API endpoint reachability without full collection.",
    )
    group.add_argument(
        "--collect",
        choices=["competitions", "complexes", "rankings", "all"],
        help="Collect specified dataset or 'all' datasets sequentially.",
    )
    group.add_argument(
        "--validate",
        action="store_true",
        help="Validate locally saved processed CSV datasets without invoking the API.",
    )

    args = parser.parse_args()

    exit_code = 0
    if args.test:
        exit_code = run_test()
    elif args.collect:
        exit_code = run_collect(args.collect)
    elif args.validate:
        exit_code = run_validate_all()

    sys.exit(exit_code)


if __name__ == "__main__":
    main()
