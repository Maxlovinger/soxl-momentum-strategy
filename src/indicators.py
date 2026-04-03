"""Indicator calculations used by the standalone strategy implementation."""

from __future__ import annotations

import numpy as np
import pandas as pd


def ema(series: pd.Series, period: int) -> pd.Series:
    """Return an exponential moving average."""

    return series.ewm(span=period, adjust=False, min_periods=period).mean()


def sma(series: pd.Series, period: int) -> pd.Series:
    """Return a simple moving average."""

    return series.rolling(period, min_periods=period).mean()


def atr(frame: pd.DataFrame, period: int = 14) -> pd.Series:
    """Return the average true range for an OHLCV frame."""

    high_low = frame["High"] - frame["Low"]
    high_close = (frame["High"] - frame["Close"].shift(1)).abs()
    low_close = (frame["Low"] - frame["Close"].shift(1)).abs()
    true_range = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
    return true_range.rolling(period, min_periods=period).mean()


def intraday_vwap(frame: pd.DataFrame) -> pd.Series:
    """Return a session-reset VWAP for intraday data."""

    typical_price = (frame["High"] + frame["Low"] + frame["Close"]) / 3.0
    value = typical_price * frame["Volume"].fillna(0.0)
    cumulative_value = value.groupby(frame["session_date"]).cumsum()
    cumulative_volume = frame["Volume"].fillna(0.0).groupby(frame["session_date"]).cumsum()
    return cumulative_value / cumulative_volume.replace(0, np.nan)


def rsi(series: pd.Series, period: int = 14) -> pd.Series:
    """Return Wilder-style RSI."""

    delta = series.diff()
    gains = delta.clip(lower=0)
    losses = -delta.clip(upper=0)
    avg_gain = gains.ewm(alpha=1 / period, adjust=False, min_periods=period).mean()
    avg_loss = losses.ewm(alpha=1 / period, adjust=False, min_periods=period).mean()
    rs = avg_gain / avg_loss.replace(0, np.nan)
    return 100 - (100 / (1 + rs))


def max_drawdown(equity_curve: pd.Series) -> tuple[float, float]:
    """Return max drawdown in percent and dollars."""

    peak = equity_curve.cummax()
    drawdown_dollars = float((equity_curve - peak).min()) if not equity_curve.empty else 0.0
    drawdown_pct = float((equity_curve / peak - 1).min()) if not equity_curve.empty else 0.0
    return abs(drawdown_pct), abs(drawdown_dollars)

