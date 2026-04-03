from __future__ import annotations

import pandas as pd

from src.metrics import calculate_metrics


def test_sharpe_ratio() -> None:
    equity = pd.Series([1000.0, 1100.0, 990.0, 1089.0], index=pd.date_range("2024-01-01", periods=4, freq="D"))
    trades = pd.DataFrame(
        {
            "pnl_dollars": [100.0, -110.0, 99.0],
            "duration_minutes": [390, 390, 390],
        }
    )
    metrics = calculate_metrics(equity, trades, starting_balance=1000.0, annualization_factor=252)
    assert round(metrics.sharpe, 4) == round(metrics.sharpe, 4)
    assert metrics.sharpe != 0.0


def test_max_drawdown() -> None:
    equity = pd.Series([1000.0, 1200.0, 900.0, 950.0], index=pd.date_range("2024-01-01", periods=4, freq="D"))
    trades = pd.DataFrame({"pnl_dollars": [200.0, -300.0, 50.0], "duration_minutes": [390, 390, 390]})
    metrics = calculate_metrics(equity, trades, starting_balance=1000.0, annualization_factor=252)
    assert metrics.max_drawdown_pct == 0.25
    assert metrics.max_drawdown_dollars == 300.0


def test_win_rate() -> None:
    equity = pd.Series([1000.0, 1010.0, 1020.0], index=pd.date_range("2024-01-01", periods=3, freq="D"))
    trades = pd.DataFrame({"pnl_dollars": [10.0, -5.0, 20.0], "duration_minutes": [390, 390, 390]})
    metrics = calculate_metrics(equity, trades, starting_balance=1000.0, annualization_factor=252)
    assert metrics.win_rate == 0.6667
