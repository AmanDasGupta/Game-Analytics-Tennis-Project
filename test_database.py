"""Unit and integration tests for PostgreSQL database schema and connection."""

import pytest
from src.database.connection import get_db_connection, test_postgres_connectivity as check_conn
from src.database.schema import verify_tables_exist, EXPECTED_TABLES
from src.database.database_validator import validate_database_integrity


class TestDatabaseConnectionAndSchema:
    """Tests for PostgreSQL connectivity and schema structure."""

    def test_database_connectivity(self):
        result = check_conn()
        assert result["accessible"] is True
        assert "PostgreSQL" in result["version"]

    def test_table_existence(self):
        status = verify_tables_exist()
        for tbl in EXPECTED_TABLES:
            assert status[tbl] is True, f"Table '{tbl}' does not exist in tennis_analytics"

    def test_table_row_counts_non_empty(self):
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                for tbl in EXPECTED_TABLES:
                    cur.execute(f"SELECT COUNT(*) FROM {tbl};")
                    count = cur.fetchone()[0]
                    assert count > 0, f"Table '{tbl}' should have data but is empty"

    def test_primary_key_uniqueness_in_db(self):
        val = validate_database_integrity()
        assert val["is_valid"] is True
        for tbl, dups in val["duplicate_pks"].items():
            assert dups == 0, f"Table '{tbl}' has {dups} duplicate primary keys"

    def test_foreign_key_integrity_in_db(self):
        val = validate_database_integrity()
        assert val["orphaned_foreign_keys"]["competitions_category_id"] == 0
        assert val["orphaned_foreign_keys"]["venues_complex_id"] == 0
        assert val["orphaned_foreign_keys"]["rankings_competitor_id"] == 0

    def test_neutral_competitor_null_country_code(self):
        val = validate_database_integrity()
        checks = val["constraint_checks"]
        assert checks["neutral_competitors_total"] == 48
        assert checks["neutral_competitors_null_cc"] == 48

    def test_unique_ranking_snapshot_constraint(self):
        val = validate_database_integrity()
        assert val["constraint_checks"]["duplicate_ranking_snapshots"] == 0
