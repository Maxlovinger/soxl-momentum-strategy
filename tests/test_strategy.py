from __future__ import annotations

import pandas as pd

from src.strategy import SOXLMomentumStrategy, StrategyConfig


def make_daily_frame() -> pd.DataFrame:
    dates = pd.date_range("2024-01-01", periods=30, freq="B", tz="America/New_York")
    closes = [100.0] * 20 + [112.0, 115.0, 117.0, 109.0, 95.0, 92.0, 90.0, 91.0, 93.0, 96.0]
    frame = pd.DataFrame(index=dates)
    frame["Open"] = closes
    frame["High"] = [value + 1.0 for value in closes]
    frame["Low"] = [value - 1.0 for value in closes]
    frame["Close"] = closes
    frame["Volume"] = 1_000_000
    return frame


def test_no_lookahead_bias() -> None:
    frame = make_daily_frame()
    strategy = SOXLMomentumStrategy(
        StrategyConfig(mode="daily_adapted", lookback=1, breakout_multiplier=0.05, fair_value_period=3)
    )
    baseline = strategy.generate_signals(frame)

    changed = frame.copy()
    changed.iloc[-1, changed.columns.get_loc("Close")] = 500.0
    changed.iloc[-1, changed.columns.get_loc("High")] = 501.0
    changed.iloc[-1, changed.columns.get_loc("Low")] = 499.0
    updated = strategy.generate_signals(changed)

    pd.testing.assert_series_equal(baseline["exposure"].iloc[:-1], updated["exposure"].iloc[:-1], check_names=False)


def test_signal_generation() -> None:
    frame = make_daily_frame()
    strategy = SOXLMomentumStrategy(
        StrategyConfig(mode="daily_adapted", lookback=1, breakout_multiplier=0.05, fair_value_period=3)
    )
    signals = strategy.generate_signals(frame)
    assert int(signals["signal"].max()) == 1
    assert int(signals["signal"].min()) == -1


def test_stop_loss_calculation() -> None:
    strategy = SOXLMomentumStrategy()
    assert strategy.get_stop_loss(entry_price=100.0, atr_value=5.0, side=1) == 95.0
    assert strategy.get_stop_loss(entry_price=100.0, atr_value=5.0, side=-1) == 105.0


def test_take_profit_calculation() -> None:
    strategy = SOXLMomentumStrategy()
    assert strategy.get_take_profit(entry_price=100.0, atr_value=5.0, side=1) == 110.0
    assert strategy.get_take_profit(entry_price=100.0, atr_value=5.0, side=-1) == 90.0


def test_position_sizing() -> None:
    strategy = SOXLMomentumStrategy()
    assert strategy.get_position_size(account_balance=1000.0, stop_distance=5.0, entry_price=50.0) == 20

