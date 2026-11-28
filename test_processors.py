"""Unit tests for data processors (competitions, complexes, rankings)."""

import pandas as pd
import pytest

from src.processors.competition_processor import process_competitions
from src.processors.complex_processor import process_complexes
from src.processors.ranking_processor import process_rankings
from src.utils.validators import (
    validate_competitions_data,
    validate_complexes_data,
    validate_rankings_data,
)


class TestCompetitionProcessor:
    """Tests for parsing competitions JSON."""

    def test_process_competitions_normal(self):
        sample_json = {
            "generated_at": "2026-11-22T00:00:00Z",
            "competitions": [
                {
                    "id": "sr:competition:620",
                    "name": "Hopman Cup",
                    "type": "mixed",
                    "gender": "mixed",
                    "parent_id": None,
                    "category": {"id": "sr:category:181", "name": "Hopman Cup"},
                },
                {
                    "id": "sr:competition:660",
                    "name": "World Team Cup",
                    "type": "mixed",
                    "gender": "men",
                    "parent_id": "sr:competition:620",
                    "category": {"id": "sr:category:3", "name": "ATP"},
                },
            ],
        }

        cat_df, comp_df = process_competitions(sample_json)

        # Check categories
        assert len(cat_df) == 2
        assert set(cat_df.columns) == {"category_id", "category_name"}
        assert "sr:category:181" in cat_df["category_id"].values

        # Check competitions
        assert len(comp_df) == 2
        assert "competition_id" in comp_df.columns
        assert "competition_name" in comp_df.columns
        assert "parent_id" in comp_df.columns
        assert comp_df.loc[comp_df["competition_id"] == "sr:competition:660", "parent_id"].values[0] == "sr:competition:620"
        assert pd.isna(comp_df.loc[comp_df["competition_id"] == "sr:competition:620", "parent_id"].values[0])

        # Validate
        val = validate_competitions_data(cat_df, comp_df)
        assert val.is_valid
        assert val.metrics["total_competitions"] == 2
        assert val.metrics["competitions_with_parent_id"] == 1

    def test_process_competitions_empty_and_missing_fields(self):
        cat_df, comp_df = process_competitions({})
        assert cat_df.empty
        assert comp_df.empty

        # Missing category or name
        partial_json = {
            "competitions": [
                {"id": "sr:competition:999", "name": None, "type": "singles"}
            ]
        }
        c_df, comp_partial = process_competitions(partial_json)
        assert len(comp_partial) == 1
        assert pd.isna(comp_partial.iloc[0]["category_id"])

        val = validate_competitions_data(c_df, comp_partial)
        # Should flag missing name as warning, but not crash
        assert any("missing names" in w for w in val.warnings)


class TestComplexProcessor:
    """Tests for parsing complexes and nested venues JSON."""

    def test_process_complexes_normal(self):
        sample_json = {
            "complexes": [
                {
                    "id": "sr:complex:1078",
                    "name": "Estadio de La Cartuja",
                    "venues": [
                        {
                            "id": "sr:venue:74856",
                            "name": "Centre Court",
                            "city_name": "Seville",
                            "country_name": "Spain",
                            "country_code": "ESP",
                            "timezone": "Europe/Madrid",
                        },
                        {
                            "id": "sr:venue:74858",
                            "name": "Court One",
                            "city_name": "Seville",
                            "country_name": "Spain",
                            "country_code": "ESP",
                            "timezone": "Europe/Madrid",
                        },
                    ],
                }
            ]
        }

        compl_df, ven_df = process_complexes(sample_json)

        assert len(compl_df) == 1
        assert compl_df.iloc[0]["complex_id"] == "sr:complex:1078"
        assert compl_df.iloc[0]["complex_name"] == "Estadio de La Cartuja"

        assert len(ven_df) == 2
        assert set(ven_df["complex_id"].unique()) == {"sr:complex:1078"}
        assert "sr:venue:74856" in ven_df["venue_id"].values

        val = validate_complexes_data(compl_df, ven_df)
        assert val.is_valid
        assert val.metrics["orphaned_venues"] == 0

    def test_process_complexes_without_venues(self):
        sample_json = {
            "complexes": [
                {"id": "sr:complex:99", "name": "Solo Complex"}
            ]
        }
        compl_df, ven_df = process_complexes(sample_json)
        assert len(compl_df) == 1
        assert ven_df.empty


class TestRankingProcessor:
    """Tests for parsing doubles rankings and competitors JSON."""

    def test_process_rankings_normal(self):
        sample_json = {
            "rankings": [
                {
                    "name": "ATP",
                    "gender": "men",
                    "year": 2026,
                    "week": 47,
                    "competitor_rankings": [
                        {
                            "rank": 1,
                            "movement": 0,
                            "points": 8330,
                            "competitions_played": 17,
                            "competitor": {
                                "id": "sr:competitor:14898",
                                "name": "Heliovaara, Harri",
                                "country": "Finland",
                                "country_code": "FIN",
                                "abbreviation": "HEL",
                            },
                        },
                        {
                            "rank": 2,
                            "movement": -1,
                            "points": 7900,
                            "competitions_played": 19,
                            "competitor": {
                                "id": "sr:competitor:637970",
                                "name": "Patten, Henry",
                                "country": "Great Britain",
                                "country_code": "GBR",
                                "abbreviation": "PAT",
                            },
                        },
                    ],
                }
            ]
        }

        comps_df, ranks_df = process_rankings(sample_json)

        assert len(comps_df) == 2
        assert len(ranks_df) == 2

        # Check movement values preserved
        assert ranks_df.iloc[0]["movement"] == 0
        assert ranks_df.iloc[1]["movement"] == -1
        assert ranks_df.iloc[1]["points"] == 7900

        # Check competitor fields
        assert "sr:competitor:14898" in comps_df["competitor_id"].values
        heliovaara = comps_df[comps_df["competitor_id"] == "sr:competitor:14898"].iloc[0]
        assert heliovaara["country"] == "Finland"
        assert heliovaara["abbreviation"] == "HEL"

        # Validate
        val = validate_rankings_data(comps_df, ranks_df)
        assert val.is_valid
        assert val.metrics["total_ranking_records"] == 2
        assert val.metrics["orphaned_rankings"] == 0
