from __future__ import annotations

from src.backtester import EventDrivenBacktester
from src.strategy import SOXLMomentumStrategy, StrategyConfig
from src.utils import STARTING_BALANCE
from tests.test_strategy import make_daily_frame


def make_strategy() -> SOXLMomentumStrategy:
    return SOXLMomentumStrategy(
        StrategyConfig(
            mode="daily_adapted",
            lookback=1,
            breakout_multiplier=0.05,
            fair_value_period=3,
            allow_short=True,
        )
    )


def test_starting_balance() -> None:
    result = EventDrivenBacktester(make_strategy(), symbol="SOXL", interval="1d").run(make_daily_frame())
    assert result.equity_curve.iloc[0] == STARTING_BALANCE


def test_commission_applied() -> None:
    result = EventDrivenBacktester(make_strategy(), symbol="SOXL", interval="1d").run(make_daily_frame())
    trade = result.trades.iloc[0]
    gross_without_costs = (trade["exit_price"] - trade["entry_price"]) * trade["shares"]
    assert trade["pnl_dollars"] < gross_without_costs


def test_slippage_applied() -> None:
    result = EventDrivenBacktester(make_strategy(), symbol="SOXL", interval="1d").run(make_daily_frame())
    trade = result.trades.iloc[0]
    assert trade["entry_price"] != make_daily_frame().iloc[0]["Open"]


def test_no_negative_balance() -> None:
    result = EventDrivenBacktester(make_strategy(), symbol="SOXL", interval="1d").run(make_daily_frame())
    assert result.equity_curve.min() >= 0.0


def test_trade_tracking() -> None:
    result = EventDrivenBacktester(make_strategy(), symbol="SOXL", interval="1d").run(make_daily_frame())
    required = {"entry_time", "exit_time", "entry_price", "exit_price", "pnl_dollars", "duration_minutes", "signal_triggered"}
    assert required.issubset(result.trades.columns)
    assert len(result.trades) > 0

