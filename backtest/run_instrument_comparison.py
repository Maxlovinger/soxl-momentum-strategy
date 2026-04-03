"""Compare the intraday strategy across instruments."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.backtester import EventDrivenBacktester
from src.data_fetcher import fetch_recent_intraday
from src.strategy import SOXLMomentumStrategy, StrategyConfig
from src.utils import RESULTS_DIR, write_json


def main() -> None:
    """Run the same recent-window logic across multiple ETFs."""

    symbols = ["SOXL", "TQQQ", "FNGU", "QQQ", "SPY"]
    strategy = SOXLMomentumStrategy(
        StrategyConfig(
            lookback=1,
            breakout_multiplier=0.5,
            decision_cadence_minutes=20,
            vwap_confirmation=True,
            allow_short=True,
            mode="intraday",
        )
    )
    rows = []
    for symbol in symbols:
        data = fetch_recent_intraday(symbol=symbol, interval="1m")
        result = EventDrivenBacktester(strategy=strategy, symbol=symbol, interval="1m").run(data)
        buy_hold = data["Close"].iloc[-1] / data["Close"].iloc[0] - 1
        rows.append(
            {
                "symbol": symbol,
                "strategy_return_pct": result.metrics.total_return_pct,
                "strategy_final_balance": result.metrics.final_account_balance,
                "strategy_sharpe": result.metrics.sharpe,
                "strategy_max_drawdown_pct": result.metrics.max_drawdown_pct,
                "strategy_win_rate": result.metrics.win_rate,
                "strategy_total_trades": result.metrics.total_trades,
                "buy_hold_return_pct": round(float(buy_hold), 4),
            }
        )
    write_json(RESULTS_DIR / "comparison" / "benchmark_comparison.json", rows)


if __name__ == "__main__":
    main()

