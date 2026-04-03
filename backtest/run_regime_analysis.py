"""Run regime analysis using the daily-adapted backtest."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from backtest.run_10yr_backtest import main as run_daily_backtest


if __name__ == "__main__":
    run_daily_backtest()

