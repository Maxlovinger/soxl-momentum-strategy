from __future__ import annotations

import pandas as pd

from src.indicators import atr, intraday_vwap


def test_vwap_calculation() -> None:
    index = pd.date_range("2026-03-31 09:30", periods=3, freq="1min", tz="America/New_York")
    frame = pd.DataFrame(
        {
            "High": [10.0, 11.0, 12.0],
            "Low": [9.0, 10.0, 11.0],
            "Close": [9.5, 10.5, 11.5],
            "Volume": [100, 100, 100],
            "session_date": [index[0].date()] * 3,
        },
        index=index,
    )
    result = intraday_vwap(frame)
    expected = pd.Series([9.5, 10.0, 10.5], index=index)
    pd.testing.assert_series_equal(result.round(4), expected.round(4), check_names=False)


def test_atr_matches_simple_range_case() -> None:
    index = pd.date_range("2026-01-01", periods=4, freq="D", tz="America/New_York")
    frame = pd.DataFrame(
        {
            "Open": [10, 11, 12, 13],
            "High": [12, 13, 14, 15],
            "Low": [10, 11, 12, 13],
            "Close": [11, 12, 13, 14],
        },
        index=index,
    )
    result = atr(frame, period=2)
    assert round(float(result.iloc[-1]), 4) == 2.0

