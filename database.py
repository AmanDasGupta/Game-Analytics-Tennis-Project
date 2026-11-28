"""Database connection and cached query execution for Streamlit dashboard.

Connects to PostgreSQL 'tennis_analytics' using managed connections
from src.database.connection and provides Streamlit-cached execution.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple, Union
import pandas as pd
import streamlit as st

from src.config import Config
from src.database.connection import get_db_connection, test_postgres_connectivity
from src.logger import get_logger

logger = get_logger("dashboard_db")


def check_database_status() -> Dict[str, Any]:
    """Check connectivity to PostgreSQL and return status metadata."""
    try:
        status = test_postgres_connectivity()
        return status
    except Exception as exc:
        logger.error("Failed database connectivity check: %s", exc)
        return {
            "accessible": False,
            "target_db": Config.DB_NAME,
            "version": None,
            "message": str(exc),
        }


@st.cache_data(ttl=300, show_spinner=False)
def run_cached_query(sql: str, params: Optional[Tuple[Any, ...]] = None) -> pd.DataFrame:
    """Execute a read-only SELECT query against PostgreSQL with Streamlit caching.
    
    Args:
        sql: Parameterized SQL statement.
        params: Tuple of query parameters for safe binding.
        
    Returns:
        pandas DataFrame containing query results.
    """
    return run_query_internal(sql, params)


def run_query(sql: str, params: Optional[Tuple[Any, ...]] = None) -> pd.DataFrame:
    """Execute a non-cached SELECT query against PostgreSQL."""
    return run_query_internal(sql, params)


def run_query_internal(sql: str, params: Optional[Tuple[Any, ...]] = None) -> pd.DataFrame:
    """Low-level query execution handler with connection safety and logging."""
    cleaned_sql = sql.strip()
    try:
        with get_db_connection(timeout=5) as conn:
            with conn.cursor() as cur:
                if params:
                    cur.execute(cleaned_sql, params)
                else:
                    cur.execute(cleaned_sql)
                    
                if cur.description:
                    columns = [desc[0] for desc in cur.description]
                    rows = cur.fetchall()
                    return pd.DataFrame(rows, columns=columns)
                return pd.DataFrame()
    except Exception as exc:
        logger.error("Dashboard query execution error: %s | Query: %s", exc, cleaned_sql[:100])
        # Return empty DataFrame with appropriate warning
        raise RuntimeError(f"Database query failed: {exc}") from exc
