"""Tests for CSV data ingestion and transaction handling."""

import pytest
from src.database.ingestion import (
    sanitize_row_values,
    ingest_categories,
    ingest_complexes,
    ingest_table,
    INGESTION_ORDER,
)
from src.database.connection import get_db_connection


class TestIngestionMechanics:
    """Tests for data sanitization and ingestion routines."""

    def test_sanitize_row_values_nan_to_none(self):
        raw_row = {
            "str_col": " Hello ",
            "nan_col": float("nan"),
            "int_col": 42,
            "none_col": None,
        }
        clean = sanitize_row_values(raw_row)
        assert clean["str_col"] == "Hello"
        assert clean["nan_col"] is None
        assert clean["int_col"] == 42
        assert clean["none_col"] is None

    def test_idempotent_ingestion_categories(self):
        res1 = ingest_categories()
        assert res1["rows_ingested"] == 18

        # Run again - must succeed without duplicates or primary key error
        res2 = ingest_categories()
        assert res2["rows_ingested"] == 18

        with get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT COUNT(*) FROM categories;")
                count = cur.fetchone()[0]
                assert count == 18

    def test_ingest_table_invalid_name_raises(self):
        with pytest.raises(ValueError) as exc:
            ingest_table("non_existent_table")
        assert "Unknown table" in str(exc.value)

    def test_transaction_rollback_on_failed_query(self):
        """Verify that failed SQL operations roll back cleanly."""
        with pytest.raises(Exception):
            with get_db_connection() as conn:
                with conn.cursor() as cur:
                    cur.execute("INSERT INTO categories (category_id, category_name) VALUES ('test_rollback_id', NULL);")
                    # NULL for NOT NULL column will trigger rollback
        # Verify the record was not inserted
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT 1 FROM categories WHERE category_id = 'test_rollback_id';")
                assert cur.fetchone() is None
