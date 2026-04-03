"""Project-wide helpers for file IO, serialization, and time handling."""

from __future__ import annotations

import json
from dataclasses import asdict, is_dataclass
from pathlib import Path
from typing import Any

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
DATA_CACHE_DIR = DATA_DIR / "cache"
RESULTS_DIR = ROOT / "results"
DOCS_DIR = ROOT / "docs"

DEFAULT_TIMEZONE = "America/New_York"
STARTING_BALANCE = 1000.0
COMMISSION_RATE = 0.001
SLIPPAGE_RATE = 0.0005
RISK_FREE_RATE = 0.02
MAX_POSITION_FRACTION = 1.0


def ensure_directory(path: Path) -> Path:
    """Create a directory if it does not already exist and return it."""

    path.mkdir(parents=True, exist_ok=True)
    return path


def to_serializable(value: Any) -> Any:
    """Convert common Python and pandas objects to JSON-safe values."""

    if is_dataclass(value):
        return {key: to_serializable(item) for key, item in asdict(value).items()}
    if isinstance(value, Path):
        return str(value)
    if isinstance(value, pd.Timestamp):
        return value.isoformat()
    if isinstance(value, pd.Series):
        return {str(key): to_serializable(item) for key, item in value.items()}
    if isinstance(value, pd.DataFrame):
        return value.to_dict(orient="records")
    if isinstance(value, dict):
        return {str(key): to_serializable(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [to_serializable(item) for item in value]
    return value


def write_json(path: Path, payload: Any) -> None:
    """Write a JSON file with stable indentation."""

    ensure_directory(path.parent)
    path.write_text(json.dumps(to_serializable(payload), indent=2), encoding="utf-8")


def write_markdown(path: Path, content: str) -> None:
    """Write markdown text to disk."""

    ensure_directory(path.parent)
    path.write_text(content.rstrip() + "\n", encoding="utf-8")


def annualization_factor(interval: str) -> int:
    """Return the approximate number of bars per year for an interval."""

    mapping = {
        "1m": 252 * 390,
        "5m": 252 * 78,
        "15m": 252 * 26,
        "1h": 252 * 7,
        "1d": 252,
    }
    return mapping[interval]


def interval_minutes(interval: str) -> int:
    """Return bar length in minutes for supported intraday intervals."""

    mapping = {
        "1m": 1,
        "5m": 5,
        "15m": 15,
        "1h": 60,
        "1d": 390,
    }
    return mapping[interval]

