"""Unit tests for collectors and file handlers (using temporary directories and mocks)."""

import json
from unittest.mock import MagicMock, patch
import pandas as pd
import pytest

from src.collectors.competitions import fetch_competitions, save_competitions, validate_competitions
from src.collectors.complexes import fetch_complexes, save_complexes, validate_complexes
from src.collectors.rankings import fetch_doubles_rankings, save_rankings, validate_rankings
from src.utils.file_handler import (
    load_processed_csv,
    load_raw_json,
    save_processed_csv,
    save_raw_json,
    update_collection_metadata,
)


@pytest.fixture
def temp_dir(tmp_path):
    return tmp_path


class TestFileHandlers:
    """Tests for atomic file writing and metadata recording."""

    def test_save_and_load_raw_json(self, temp_dir):
        target = temp_dir / "raw" / "test.json"
        data = {"key": "value", "items": [1, 2, 3]}
        saved = save_raw_json(target, data)
        assert saved.exists()

        loaded = load_raw_json(target)
        assert loaded == data

    def test_save_and_load_csv(self, temp_dir):
        target = temp_dir / "processed" / "test.csv"
        df = pd.DataFrame({"col_a": ["x", "y"], "col_b": [10, 20]})
        saved = save_processed_csv(target, df)
        assert saved.exists()

        loaded_df = load_processed_csv(target)
        assert len(loaded_df) == 2
        assert list(loaded_df["col_a"]) == ["x", "y"]

    def test_metadata_update(self, temp_dir, monkeypatch):
        meta_file = temp_dir / "metadata" / "collection_metadata.json"
        monkeypatch.setattr("src.config.Config.COLLECTION_METADATA_FILE", meta_file)

        entry = update_collection_metadata(
            dataset_name="test_dataset",
            endpoint="test.json",
            http_status=200,
            record_count=42,
            success=True,
        )

        assert meta_file.exists()
        with open(meta_file, "r", encoding="utf-8") as f:
            meta_json = json.load(f)

        assert "test_dataset" in meta_json["datasets"]
        assert meta_json["datasets"]["test_dataset"]["record_count"] == 42
        assert meta_json["datasets"]["test_dataset"]["http_status"] == 200
        assert len(meta_json["history"]) == 1


class TestCollectorPipelines:
    """Tests for collectors execution with mocked client."""

    def test_competitions_collector_flow(self, temp_dir):
        mock_client = MagicMock()
        mock_raw = {
            "competitions": [
                {
                    "id": "sr:competition:1",
                    "name": "Test Cup",
                    "type": "singles",
                    "gender": "men",
                    "category": {"id": "sr:cat:1", "name": "ATP"},
                }
            ]
        }
        mock_client.get.return_value = (200, mock_raw, {})

        status, data = fetch_competitions(mock_client)
        assert status == 200
        assert "competitions" in data

        raw_f = temp_dir / "competitions.json"
        cat_f = temp_dir / "categories.csv"
        comp_f = temp_dir / "competitions.csv"

        save_competitions(data, raw_f, cat_f, comp_f)
        assert raw_f.exists()
        assert cat_f.exists()
        assert comp_f.exists()

        val = validate_competitions(load_processed_csv(cat_f), load_processed_csv(comp_f))
        assert val.is_valid
        assert val.metrics["total_competitions"] == 1

    def test_complexes_collector_flow(self, temp_dir):
        mock_client = MagicMock()
        mock_raw = {
            "complexes": [
                {
                    "id": "sr:complex:5",
                    "name": "Grand Arena",
                    "venues": [
                        {
                            "id": "sr:venue:501",
                            "name": "Court 1",
                            "city_name": "Paris",
                            "country_name": "France",
                            "country_code": "FRA",
                            "timezone": "Europe/Paris",
                        }
                    ],
                }
            ]
        }
        mock_client.get.return_value = (200, mock_raw, {})

        status, data = fetch_complexes(mock_client)
        assert status == 200

        raw_f = temp_dir / "complexes.json"
        comp_f = temp_dir / "complexes.csv"
        ven_f = temp_dir / "venues.csv"

        save_complexes(data, raw_f, comp_f, ven_f)
        assert raw_f.exists()
        assert comp_f.exists()
        assert ven_f.exists()

        val = validate_complexes(load_processed_csv(comp_f), load_processed_csv(ven_f))
        assert val.is_valid
        assert val.metrics["total_venues"] == 1

    def test_rankings_collector_flow(self, temp_dir):
        mock_client = MagicMock()
        mock_raw = {
            "rankings": [
                {
                    "name": "ATP",
                    "competitor_rankings": [
                        {
                            "rank": 1,
                            "movement": 0,
                            "points": 5000,
                            "competitions_played": 15,
                            "competitor": {
                                "id": "sr:competitor:100",
                                "name": "Player A",
                                "country": "USA",
                                "country_code": "USA",
                                "abbreviation": "PLA",
                            },
                        }
                    ],
                }
            ]
        }
        mock_client.get.return_value = (200, mock_raw, {})

        status, data = fetch_doubles_rankings(mock_client)
        assert status == 200

        raw_f = temp_dir / "doubles_rankings.json"
        comp_f = temp_dir / "competitors.csv"
        rank_f = temp_dir / "competitor_rankings.csv"

        save_rankings(data, raw_f, comp_f, rank_f)
        assert raw_f.exists()
        assert comp_f.exists()
        assert rank_f.exists()

        val = validate_rankings(load_processed_csv(comp_f), load_processed_csv(rank_f))
        assert val.is_valid
        assert val.metrics["total_ranking_records"] == 1
