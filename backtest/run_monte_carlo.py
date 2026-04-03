"""Run Monte Carlo simulations from the daily-adapted trade distribution."""

from __future__ import annotations

import sys
from pathlib import Path
import json

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.utils import RESULTS_DIR, STARTING_BALANCE, write_json


def main() -> None:
    """Bootstrap trade outcomes to estimate path dispersion."""

    source = RESULTS_DIR / "extended" / "soxl_daily_adapted_10yr.json"
    payload = json.loads(source.read_text(encoding="utf-8"))
    trades = payload.get("trades", [])
    if not trades:
        write_json(RESULTS_DIR / "monte_carlo" / "mc_results.json", {"error": "No trades available for simulation."})
        return
    trade_returns = np.array([trade["pnl_percent"] for trade in trades], dtype=float)
    simulations = []
    rng = np.random.default_rng(42)
    for _ in range(10000):
        sampled = rng.choice(trade_returns, size=len(trade_returns), replace=True)
        equity = STARTING_BALANCE
        for value in sampled:
            equity *= 1 + value
        simulations.append(equity)
    simulations = np.array(simulations)
    payload = {
        "simulation_count": 10000,
        "median_final_balance": round(float(np.median(simulations)), 2),
        "p5_final_balance": round(float(np.percentile(simulations, 5)), 2),
        "p95_final_balance": round(float(np.percentile(simulations, 95)), 2),
        "probability_of_profit": round(float((simulations > STARTING_BALANCE).mean()), 4),
        "probability_of_gt_20pct_return": round(float((simulations > STARTING_BALANCE * 1.2).mean()), 4),
    }
    write_json(RESULTS_DIR / "monte_carlo" / "mc_results.json", payload)


if __name__ == "__main__":
    main()
