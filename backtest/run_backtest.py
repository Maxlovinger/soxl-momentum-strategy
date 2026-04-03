"""Run the validated recent-window intraday backtests."""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.backtester import BacktestResult, EventDrivenBacktester
from src.data_fetcher import fetch_recent_intraday
from src.strategy import SOXLMomentumStrategy, StrategyConfig
from src.utils import RESULTS_DIR, write_json


def result_payload(result: BacktestResult, buy_hold_return_pct: float) -> dict:
    """Convert a backtest result to a JSON-safe payload."""

    return {
        "symbol": result.symbol,
        "interval": result.interval,
        "strategy_name": result.strategy_name,
        "metrics": result.metrics.to_dict(),
        "buy_hold_return_pct": round(float(buy_hold_return_pct), 4),
        "trade_count": int(len(result.trades)),
        "trades": result.trades.to_dict(orient="records"),
        "monthly_returns": {str(k): round(float(v), 6) for k, v in result.monthly_returns.items()},
    }


def run_symbol(symbol: str) -> tuple[BacktestResult, pd.DataFrame]:
    """Fetch data, run the strategy, and return both result and raw frame."""

    data = fetch_recent_intraday(symbol=symbol, interval="1m")
    strategy = SOXLMomentumStrategy(
        StrategyConfig(
            lookback=1,
            breakout_multiplier=0.5,
            decision_cadence_minutes=20,
            vwap_confirmation=True,
            allow_short=True,
            mode="intraday",
            use_protective_orders=False,
        )
    )
    result = EventDrivenBacktester(strategy=strategy, symbol=symbol, interval="1m").run(data)
    return result, data


def main() -> None:
    """Run the standalone intraday validation set."""

    primary_dir = RESULTS_DIR / "primary"
    symbols = ["SOXL", "TQQQ", "FNGU"]
    results: dict[str, BacktestResult] = {}
    frames: dict[str, pd.DataFrame] = {}

    for symbol in symbols:
        result, frame = run_symbol(symbol)
        results[symbol] = result
        frames[symbol] = frame
        buy_hold = frame["Close"].iloc[-1] / frame["Close"].iloc[0] - 1
        write_json(primary_dir / f"{symbol.lower()}_1m_results.json", result_payload(result, buy_hold))

    combined = pd.concat({symbol: result.equity_curve for symbol, result in results.items()}, axis=1, sort=True).sort_index().ffill().dropna()
    rebased = combined.apply(lambda column: column / column.iloc[0])
    basket = rebased.mean(axis=1) * 1000.0
    basket_payload = {
        "symbols": symbols,
        "final_account_balance": round(float(basket.iloc[-1]), 2),
        "total_return_pct": round(float(basket.iloc[-1] / basket.iloc[0] - 1), 4),
        "max_drawdown_pct": round(float(abs((basket / basket.cummax() - 1).min())), 4),
    }
    write_json(primary_dir / "basket_results.json", basket_payload)


if __name__ == "__main__":
    main()
