"""Configuration module for SportRadar Tennis Analytics pipeline.

Loads environment variables, defines paths, and configures API settings securely.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Optional
from dotenv import load_dotenv

# Base project directory
BASE_DIR = Path(__file__).resolve().parent.parent

# Load .env file explicitly from the project root
load_dotenv(dotenv_path=BASE_DIR / ".env", override=True)


def sync_streamlit_secrets() -> None:
    """Synchronize Streamlit Cloud secrets into os.environ if running on Streamlit Cloud."""
    try:
        import streamlit as st
        if hasattr(st, "secrets"):
            for k in st.secrets:
                try:
                    val = str(st.secrets[k]).strip()
                    os.environ[k] = val
                    if k == "DB_PORT":
                        Config.DB_PORT = int(val)
                    elif hasattr(Config, k):
                        setattr(Config, k, val)
                    if k == "SPORTRADAR_API_KEY":
                        Config.API_KEY = val
                    elif k == "SPORTRADAR_BASE_URL":
                        Config.BASE_URL = val
                    elif k == "SPORTRADAR_ACCESS_LEVEL":
                        Config.ACCESS_LEVEL = val
                    elif k == "SPORTRADAR_API_VERSION":
                        Config.API_VERSION = val
                    elif k == "SPORTRADAR_LANGUAGE":
                        Config.LANGUAGE = val
                    elif k == "SPORTRADAR_FORMAT":
                        Config.FORMAT = val
                except Exception:
                    pass
    except Exception:
        pass


sync_streamlit_secrets()


def mask_api_key(key: Optional[str]) -> str:
    """Mask an API key for safe logging and display.
    
    Shows only the first 4 and last 3 characters if length > 8,
    otherwise returns '***'.
    """
    if not key:
        return "<NOT_SET>"
    if len(key) <= 8:
        return "***"
    return f"{key[:4]}...{key[-3:]}"


class Config:
    """Pipeline and API configuration settings."""

    # Base directories
    PROJECT_ROOT: Path = BASE_DIR
    DATA_DIR: Path = BASE_DIR / "data"
    RAW_DIR: Path = DATA_DIR / "raw"
    PROCESSED_DIR: Path = DATA_DIR / "processed"
    METADATA_DIR: Path = DATA_DIR / "metadata"
    LOGS_DIR: Path = BASE_DIR / "logs"

    # Raw data files
    RAW_COMPETITIONS_FILE: Path = RAW_DIR / "competitions.json"
    RAW_COMPLEXES_FILE: Path = RAW_DIR / "complexes.json"
    RAW_RANKINGS_FILE: Path = RAW_DIR / "doubles_rankings.json"

    # Processed CSV files
    CATEGORIES_CSV: Path = PROCESSED_DIR / "categories.csv"
    COMPETITIONS_CSV: Path = PROCESSED_DIR / "competitions.csv"
    COMPLEXES_CSV: Path = PROCESSED_DIR / "complexes.csv"
    VENUES_CSV: Path = PROCESSED_DIR / "venues.csv"
    COMPETITORS_CSV: Path = PROCESSED_DIR / "competitors.csv"
    COMPETITOR_RANKINGS_CSV: Path = PROCESSED_DIR / "competitor_rankings.csv"

    # Metadata file
    COLLECTION_METADATA_FILE: Path = METADATA_DIR / "collection_metadata.json"

    # API Configuration
    API_KEY: str = os.getenv("SPORTRADAR_API_KEY", "").strip()
    ACCESS_LEVEL: str = os.getenv("SPORTRADAR_ACCESS_LEVEL", "trial").strip()
    API_VERSION: str = os.getenv("SPORTRADAR_API_VERSION", "v3").strip()
    LANGUAGE: str = os.getenv("SPORTRADAR_LANGUAGE", "en").strip()
    FORMAT: str = os.getenv("SPORTRADAR_FORMAT", "json").strip()
    BASE_URL: str = os.getenv("SPORTRADAR_BASE_URL", "https://api.sportradar.com/tennis").rstrip("/")

    # Rate Limiting & Networking
    # 1 QPS enforced with 1.1s safe delay buffer
    RATE_LIMIT_DELAY: float = 1.1
    REQUEST_TIMEOUT: int = 30
    MAX_RETRIES: int = 3
    BACKOFF_FACTOR: float = 2.0

    # PostgreSQL Database Configuration
    DB_HOST: str = os.getenv("DB_HOST", "localhost").strip()
    DB_PORT: int = int(os.getenv("DB_PORT", "5432").strip())
    DB_NAME: str = os.getenv("DB_NAME", "tennis_analytics").strip()
    DB_USER: str = os.getenv("DB_USER", "postgres").strip()
    DB_PASSWORD: str = os.getenv("DB_PASSWORD", "").strip()

    # SQL and Docs Directories
    SQL_DIR: Path = BASE_DIR / "sql"
    DOCS_DB_DIR: Path = BASE_DIR / "docs" / "database"

    @classmethod
    def get_connection_kwargs(cls, dbname: Optional[str] = None) -> dict:
        """Return connection dictionary for psycopg."""
        sync_streamlit_secrets()
        host = os.getenv("DB_HOST", cls.DB_HOST).strip()
        port = int(os.getenv("DB_PORT", str(cls.DB_PORT)).strip())
        user = os.getenv("DB_USER", cls.DB_USER).strip()
        password = os.getenv("DB_PASSWORD", cls.DB_PASSWORD).strip()
        db = dbname or os.getenv("DB_NAME", cls.DB_NAME).strip()
        return {
            "host": host,
            "port": port,
            "user": user,
            "password": password,
            "dbname": db,
        }

    @classmethod
    def validate(cls) -> None:
        """Validate critical configuration parameters."""
        if not cls.API_KEY or cls.API_KEY == "your_actual_key_here":
            raise ValueError(
                "SPORTRADAR_API_KEY is not configured or is a placeholder in .env. "
                "Please configure a valid API key."
            )

    @classmethod
    def ensure_directories(cls) -> None:
        """Ensure all required directories exist."""
        for directory in [
            cls.RAW_DIR,
            cls.PROCESSED_DIR,
            cls.METADATA_DIR,
            cls.LOGS_DIR,
        ]:
            directory.mkdir(parents=True, exist_ok=True)
