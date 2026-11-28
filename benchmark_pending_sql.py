"""Benchmark the revised PDF-required Q03 and Q05 queries on the local DB.

Run from the project root:
    python scripts/benchmark_pending_sql.py

The script performs one warm-up and five measured EXPLAIN ANALYZE runs per
query. It reads database credentials from the project's .env via src.config;
it never prints credentials or API keys.
"""
from __future__ import annotations

import json
import re
import statistics
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


def extract_query(sql_text: str, query_id: str, next_query_id: str) -> str:
    """Extract one numbered SQL query block and remove SQL comment lines."""
    start_match = re.search(rf"(?im)^\s*--\s*{re.escape(query_id)}\s*:.*$", sql_text)
    if not start_match:
        raise ValueError(f"Could not find marker {query_id} in sql/05_analytics_queries.sql")
    tail = sql_text[start_match.end():]
    end_match = re.search(rf"(?im)^\s*--\s*{re.escape(next_query_id)}\s*:.*$", tail)
    block = tail[:end_match.start()] if end_match else tail
    lines = [line for line in block.splitlines() if not line.lstrip().startswith("--")]
    query = "\n".join(lines).strip()
    if not query:
        raise ValueError(f"Query {query_id} is empty")
    if not query.endswith(";"):
        query += ";"
    if not re.match(r"(?is)^SELECT\b", query):
        raise ValueError(f"Query {query_id} is not a SELECT statement")
    return query


def load_explain_json(value: Any) -> dict[str, Any]:
    if isinstance(value, str):
        value = json.loads(value)
    if isinstance(value, list):
        value = value[0]
    if not isinstance(value, dict) or "Plan" not in value:
        raise ValueError("Unexpected EXPLAIN JSON result format")
    return value


def main() -> int:
    try:
        import psycopg
        from src.config import Config
    except Exception as exc:
        print(f"ERROR: Project dependencies/config could not be imported: {exc}")
        return 2

    query_file = PROJECT_ROOT / "sql" / "05_analytics_queries.sql"
    if not query_file.is_file():
        print(f"ERROR: SQL file not found: {query_file}")
        return 2

    try:
        sql_text = query_file.read_text(encoding="utf-8")
        queries = {
            "Q03": extract_query(sql_text, "Q03", "Q04"),
            "Q05": extract_query(sql_text, "Q05", "Q06"),
        }
    except Exception as exc:
        print(f"ERROR: Could not read Q03/Q05 SQL definitions: {exc}")
        return 2

    results: dict[str, dict[str, Any]] = {}
    try:
        conn_kwargs = Config.get_connection_kwargs()
        if not conn_kwargs.get("password"):
            print("ERROR: DB_PASSWORD is not configured in the project .env file.")
            return 2
        with psycopg.connect(**conn_kwargs) as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT version()")
                db_version = str(cur.fetchone()[0]).splitlines()[0]

                print("TENNIS ANALYTICS — Q03/Q05 SQL BENCHMARK")
                print(f"Database: {Config.DB_NAME}")
                print(f"Server: {db_version}")
                print("Method: one warm-up + five measured EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) runs")
                print("No rows are inserted, updated, or deleted.\n")

                for query_id, query in queries.items():
                    timings: list[float] = []
                    planning: list[float] = []
                    row_counts: list[int] = []
                    buffer_stats: dict[str, int] = {}
                    for run_index in range(6):
                        cur.execute("EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) " + query)
                        explain = load_explain_json(cur.fetchone()[0])
                        if run_index == 0:
                            continue  # warm-up, exclude from summary
                        timings.append(float(explain.get("Execution Time", 0.0)))
                        planning.append(float(explain.get("Planning Time", 0.0)))
                        plan = explain["Plan"]
                        row_counts.append(int(plan.get("Actual Rows", 0)))
                        for key in ("Shared Hit Blocks", "Shared Read Blocks", "Temp Read Blocks", "Temp Written Blocks"):
                            buffer_stats[key] = buffer_stats.get(key, 0) + int(plan.get(key, 0))

                    results[query_id] = {
                        "measured_runs": len(timings),
                        "execution_times_ms": timings,
                        "planning_times_ms": planning,
                        "median_execution_ms": statistics.median(timings),
                        "median_planning_ms": statistics.median(planning),
                        "actual_rows_each_run": row_counts,
                        "buffer_totals_over_measured_runs": buffer_stats,
                    }
                    item = results[query_id]
                    print(f"{query_id}: median execution={item['median_execution_ms']:.3f} ms; "
                          f"median planning={item['median_planning_ms']:.3f} ms; "
                          f"actual rows={row_counts}")

    except Exception as exc:
        print(f"ERROR: Benchmark failed: {type(exc).__name__}: {exc}")
        print("Check PostgreSQL is running and the local .env DB settings are correct.")
        return 1

    generated_at = datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")
    report_dir = PROJECT_ROOT / "docs" / "analytics"
    report_dir.mkdir(parents=True, exist_ok=True)
    report_path = report_dir / "Q03_Q05_BENCHMARK_RESULTS.md"

    lines = [
        "# Q03 and Q05 Benchmark Results",
        "",
        f"- Generated: {generated_at}",
        f"- Database: `{Config.DB_NAME}`",
        f"- PostgreSQL: `{db_version}`",
        "- Method: one warm-up followed by five measured runs using `EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON)`.",
        "- Scope: read-only SELECT queries; no data modifications were performed.",
        "",
        "| Query | Median execution (ms) | Median planning (ms) | Actual rows per measured run |",
        "|---|---:|---:|---|",
    ]
    for query_id, item in results.items():
        lines.append(
            f"| {query_id} | {item['median_execution_ms']:.3f} | "
            f"{item['median_planning_ms']:.3f} | "
            f"{', '.join(map(str, item['actual_rows_each_run']))} |"
        )
    lines.extend(["", "## Raw execution timings", ""])
    for query_id, item in results.items():
        lines.append(f"### {query_id}")
        lines.append("")
        lines.append("Execution times (ms): " + ", ".join(f"{x:.3f}" for x in item["execution_times_ms"]))
        lines.append("Planning times (ms): " + ", ".join(f"{x:.3f}" for x in item["planning_times_ms"]))
        lines.append("")
    report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    print(f"\n[SUCCESS] Benchmark completed. Results saved to: {report_path.relative_to(PROJECT_ROOT)}")
    print("Share the console output or this generated Markdown report; do not share your .env file.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
