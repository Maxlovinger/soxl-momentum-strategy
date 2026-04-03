"""Market data access layer with yfinance first and API fallbacks."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

import pandas as pd
import requests
import yfinance as yf

from src.utils import DATA_CACHE_DIR, DEFAULT_TIMEZONE, ensure_directory


INTRADAY_PERIODS = {
    "1m": "8d",
    "5m": "60d",
    "15m": "60d",
    "1h": "730d",
}


@dataclass(slots=True)
class DataRequest:
    """Simple request container used across fetch methods."""

    symbol: str
    interval: str
    start: str | None = None
    end: str | None = None
    period: str | None = None


def fetch_with_fallbacks(request: DataRequest) -> pd.DataFrame:
    """Fetch data with yfinance first, then optional API fallbacks."""

    attempts: list[Callable[[DataRequest], pd.DataFrame]] = [
        fetch_yfinance,
        fetch_alpha_vantage,
        fetch_twelve_data,
        fetch_polygon,
    ]
    for fetcher in attempts:
        try:
            frame = fetcher(request)
            if frame is not None and not frame.empty:
                return normalize_ohlcv(frame)
        except Exception:
            continue
    raise RuntimeError(f"Unable to fetch {request.symbol} {request.interval} data from available sources.")


def fetch_yfinance(request: DataRequest) -> pd.DataFrame:
    """Fetch market data from yfinance and cache the raw CSV."""

    ensure_directory(DATA_CACHE_DIR)
    cache_path = DATA_CACHE_DIR / cache_name(request)
    legacy_cache_path = DATA_CACHE_DIR / f"{request.symbol.upper()}_{request.interval}.csv"
    if cache_path.exists():
        frame = pd.read_csv(cache_path, index_col=0, skiprows=[1])
    elif legacy_cache_path.exists():
        frame = pd.read_csv(legacy_cache_path, index_col=0, skiprows=[1])
        frame.to_csv(cache_path)
    else:
        kwargs = {
            "interval": request.interval,
            "auto_adjust": False,
            "progress": False,
            "threads": False,
        }
        if request.interval == "1d":
            if request.start is not None:
                kwargs["start"] = request.start
            if request.end is not None:
                kwargs["end"] = request.end
            if "start" not in kwargs:
                kwargs["period"] = request.period or "max"
        else:
            kwargs["period"] = request.period or INTRADAY_PERIODS.get(request.interval, "60d")
            kwargs["prepost"] = True
        frame = yf.download(request.symbol, **kwargs)
        frame.to_csv(cache_path)
        frame = pd.read_csv(cache_path, index_col=0, skiprows=[1])
    return frame


def fetch_alpha_vantage(request: DataRequest) -> pd.DataFrame:
    """Fetch intraday data from Alpha Vantage when an API key is present."""

    api_key = os.getenv("ALPHAVANTAGE_API_KEY")
    if not api_key or request.interval == "1d":
        return pd.DataFrame()
    interval_map = {"1m": "1min", "5m": "5min", "15m": "15min", "1h": "60min"}
    response = requests.get(
        "https://www.alphavantage.co/query",
        params={
            "function": "TIME_SERIES_INTRADAY",
            "symbol": request.symbol,
            "interval": interval_map[request.interval],
            "outputsize": "full",
            "apikey": api_key,
        },
        timeout=30,
    )
    response.raise_for_status()
    payload = response.json()
    key = next((item for item in payload.keys() if item.startswith("Time Series")), None)
    if key is None:
        return pd.DataFrame()
    frame = pd.DataFrame.from_dict(payload[key], orient="index").rename(
        columns={
            "1. open": "Open",
            "2. high": "High",
            "3. low": "Low",
            "4. close": "Close",
            "5. volume": "Volume",
        }
    )
    return frame


def fetch_twelve_data(request: DataRequest) -> pd.DataFrame:
    """Fetch data from Twelve Data when an API key is present."""

    api_key = os.getenv("TWELVE_DATA_API_KEY")
    if not api_key:
        return pd.DataFrame()
    response = requests.get(
        "https://api.twelvedata.com/time_series",
        params={
            "symbol": request.symbol,
            "interval": request.interval,
            "apikey": api_key,
            "outputsize": 5000,
            "format": "JSON",
        },
        timeout=30,
    )
    response.raise_for_status()
    payload = response.json()
    values = payload.get("values")
    if not values:
        return pd.DataFrame()
    frame = pd.DataFrame(values).rename(
        columns={"datetime": "Datetime", "open": "Open", "high": "High", "low": "Low", "close": "Close", "volume": "Volume"}
    )
    frame = frame.set_index("Datetime")
    return frame


def fetch_polygon(request: DataRequest) -> pd.DataFrame:
    """Fetch data from Polygon when an API key is present."""

    api_key = os.getenv("POLYGON_API_KEY")
    if not api_key:
        return pd.DataFrame()
    multiplier_map = {"1m": (1, "minute"), "5m": (5, "minute"), "15m": (15, "minute"), "1h": (1, "hour"), "1d": (1, "day")}
    multiplier, timespan = multiplier_map[request.interval]
    start = request.start or "2020-01-01"
    end = request.end or pd.Timestamp.utcnow().strftime("%Y-%m-%d")
    url = f"https://api.polygon.io/v2/aggs/ticker/{request.symbol}/range/{multiplier}/{timespan}/{start}/{end}"
    response = requests.get(url, params={"adjusted": "false", "sort": "asc", "limit": 50000, "apiKey": api_key}, timeout=30)
    response.raise_for_status()
    payload = response.json()
    results = payload.get("results", [])
    if not results:
        return pd.DataFrame()
    frame = pd.DataFrame(results).rename(columns={"t": "Datetime", "o": "Open", "h": "High", "l": "Low", "c": "Close", "v": "Volume"})
    frame["Datetime"] = pd.to_datetime(frame["Datetime"], unit="ms", utc=True)
    frame = frame.set_index("Datetime")
    return frame


def fetch_recent_intraday(symbol: str, interval: str) -> pd.DataFrame:
    """Convenience wrapper for recent-window intraday data."""

    return fetch_with_fallbacks(DataRequest(symbol=symbol, interval=interval))


def fetch_daily_history(symbol: str, start: str | None = None, end: str | None = None) -> pd.DataFrame:
    """Convenience wrapper for long-history daily data."""

    return fetch_with_fallbacks(DataRequest(symbol=symbol, interval="1d", start=start, end=end, period="max"))


def normalize_ohlcv(frame: pd.DataFrame) -> pd.DataFrame:
    """Normalize provider-specific frames into a consistent OHLCV shape."""

    out = frame.copy()
    if isinstance(out.columns, pd.MultiIndex):
        out.columns = out.columns.get_level_values(0)
    out.columns = [str(column).title() for column in out.columns]
    out.index = pd.to_datetime(out.index.astype(str), utc=True, errors="coerce", format="mixed")
    out = out[~out.index.isna()].copy()
    out.index = out.index.tz_convert(DEFAULT_TIMEZONE) if out.index.tz is not None else out.index.tz_localize(DEFAULT_TIMEZONE)
    keep = [column for column in ["Open", "High", "Low", "Close", "Volume"] if column in out.columns]
    out = out[keep].copy().dropna(subset=["Open", "High", "Low", "Close"])
    for column in keep:
        out[column] = pd.to_numeric(out[column], errors="coerce")
    out = out.dropna(subset=["Open", "High", "Low", "Close"])
    out = out.sort_index()
    return out


def cache_name(request: DataRequest) -> str:
    """Return a stable cache file name for a data request."""

    suffix = request.period or request.start or "max"
    return f"{request.symbol.lower()}_{request.interval}_{suffix}.csv"
