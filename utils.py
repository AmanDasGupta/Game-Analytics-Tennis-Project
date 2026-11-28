"""Utility helper functions for Streamlit Tennis Analytics Dashboard."""

from __future__ import annotations

from typing import Any, Optional, Union
import pandas as pd


def format_number(val: Optional[Union[int, float]]) -> str:
    """Format integers and floats with thousand separators."""
    if val is None or pd.isna(val):
        return "N/A"
    try:
        if isinstance(val, (int, float)) and float(val).is_integer():
            return f"{int(val):,}"
        return f"{float(val):,.2f}"
    except (ValueError, TypeError):
        return str(val)


def format_percentage(val: Optional[Union[int, float]]) -> str:
    """Format percentage values with a single decimal place."""
    if val is None or pd.isna(val):
        return "0.0%"
    try:
        return f"{float(val):.1f}%"
    except (ValueError, TypeError):
        return str(val)


def format_movement(val: Optional[int]) -> str:
    """Format ranking movement with directional symbols and delta."""
    if val is None or pd.isna(val):
        return "—"
    try:
        int_val = int(val)
        if int_val > 0:
            return f"▲ +{int_val}"
        elif int_val < 0:
            return f"▼ {int_val}"
        return "• 0"
    except (ValueError, TypeError):
        return str(val)


def format_country_code(code: Optional[str]) -> str:
    """Handle NULL country code display without altering source database."""
    if code is None or pd.isna(code) or str(code).strip() == "":
        return "NEU"
    return str(code).strip().upper()


def format_country_name(name: Optional[str]) -> str:
    """Ensure clean display of country names, preserving Neutral athlete protocol."""
    if name is None or pd.isna(name) or str(name).strip() == "":
        return "Neutral"
    return str(name).strip()
