"""Run the long-history daily-adapted backtest."""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.backtester import EventDrivenBacktester
from src.data_fetcher import fetch_daily_history
from src.regime_classifier import classify_regimes
from src.strategy import SOXLMomentumStrategy, StrategyConfig
from src.utils import RESULTS_DIR, write_json


def buy_hold_payload(symbol: str, frame: pd.DataFrame) -> dict:
    """Return buy-and-hold summary over the same period."""

    start_balance = 1000.0
    growth = frame["Close"].iloc[-1] / frame["Close"].iloc[0]
    elapsed_days = max((frame.index[-1] - frame.index[0]).days, 1)
    cagr = growth ** (365.25 / elapsed_days) - 1
    equity = frame["Close"] / frame["Close"].iloc[0] * start_balance
    max_dd = abs(float((equity / equity.cummax() - 1).min()))
    return {
        "symbol": symbol,
        "final_balance": round(float(start_balance * growth), 2),
        "total_return_pct": round(float(growth - 1), 4),
        "cagr": round(float(cagr), 4),
        "max_drawdown_pct": round(max_dd, 4),
    }


def main() -> None:
    """Run the daily-adapted translation of the intraday strategy."""

    strategy = SOXLMomentumStrategy(
        StrategyConfig(
            lookback=1,
            breakout_multiplier=0.5,
            decision_cadence_minutes=390,
            vwap_confirmation=False,
            allow_short=True,
            mode="daily_adapted",
            fair_value_period=20,
            use_protective_orders=False,
        )
    )
    soxl = fetch_daily_history("SOXL")
    result = EventDrivenBacktester(strategy=strategy, symbol="SOXL", interval="1d").run(soxl)
    write_json(
        RESULTS_DIR / "extended" / "soxl_daily_adapted_10yr.json",
        {
            "adaptation_note": "This is a daily-bar translation of the intraday strategy. VWAP is replaced by a 20-day moving average and the breakout threshold is scaled by daily ATR.",
            "symbol": "SOXL",
            "metrics": result.metrics.to_dict(),
            "trades": result.trades.to_dict(orient="records"),
        },
    )

    yearly_breakdown = {str(index.year): round(float(value), 6) for index, value in result.yearly_returns.items()}
    write_json(RESULTS_DIR / "extended" / "yearly_breakdown.json", yearly_breakdown)

    regimes = classify_regimes(soxl)
    trades = result.trades.copy()
    if not trades.empty:
        trades["entry_date"] = pd.to_datetime(trades["entry_time"], utc=True).dt.tz_convert("America/New_York").dt.normalize()
        regimes = regimes.copy()
        regimes["entry_date"] = regimes.index.normalize()
        merged = trades.merge(regimes[["entry_date", "regime"]], on="entry_date", how="left")
        grouped = merged.groupby("regime").agg(
            trades=("pnl_dollars", "count"),
            total_pnl=("pnl_dollars", "sum"),
            avg_pnl=("pnl_dollars", "mean"),
            win_rate=("pnl_dollars", lambda series: float((series > 0).mean())),
        )
        regime_payload = grouped.reset_index().to_dict(orient="records")
    else:
        regime_payload = []
    write_json(RESULTS_DIR / "extended" / "regime_breakdown.json", regime_payload)

    comparisons = [buy_hold_payload(symbol, fetch_daily_history(symbol)) for symbol in ["SOXL", "QQQ", "SPY", "TQQQ"]]
    write_json(RESULTS_DIR / "comparison" / "daily_benchmark_comparison.json", comparisons)


if __name__ == "__main__":
    main()
