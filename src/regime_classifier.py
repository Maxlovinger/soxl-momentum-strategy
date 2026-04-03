"""Simple market regime classification utilities."""

from __future__ import annotations

import pandas as pd

from src.indicators import atr, sma


def classify_regimes(frame: pd.DataFrame) -> pd.DataFrame:
    """Label bars by trend and volatility regime using daily data."""

    out = frame.copy().sort_index()
    out["atr_pct"] = atr(out, 14) / out["Close"]
    out["ma20"] = sma(out["Close"], 20)
    out["ma20_slope"] = out["ma20"].diff(5)
    out["trend_regime"] = "sideways"
    out.loc[out["ma20_slope"] > 0, "trend_regime"] = "trending_up"
    out.loc[out["ma20_slope"] < 0, "trend_regime"] = "trending_down"
    out["vol_regime"] = "medium_vol"
    out.loc[out["atr_pct"] < 0.01, "vol_regime"] = "low_vol"
    out.loc[out["atr_pct"] > 0.02, "vol_regime"] = "high_vol"
    out["regime"] = out["trend_regime"] + "_" + out["vol_regime"]
    return out
