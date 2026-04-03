# SOXL Intraday Momentum Strategy

> A systematic momentum trading project focused on leveraged semiconductor ETFs. The strategy was discovered after researching and backtesting 20+ intraday ideas in a larger lab, then rewritten here as a clean standalone repository with honest documentation.

## Performance Summary

| Metric | Archived 1m Source Window | Standalone 1m Clean Room | 10-Year Daily Adapted | Buy & Hold SOXL |
|--------|----------------------------|---------------------------|-----------------------|-----------------|
| Starting Balance | $1,000 | $1,000 | $1,000 | $1,000 |
| Final Balance | $1,425.87 | $1,381.89 | $19.58 | $79,863.74 |
| Total Return | 42.59% | 38.19% | -98.04% | 7,886.37% |
| CAGR | n/a | n/a | -21.82% | 31.36% |
| Sharpe Ratio | 7.4392 | 13.6859 | -0.1349 | n/a |
| Max Drawdown | 10.06% | 10.00% | 98.83% | 90.51% |
| Win Rate | 85.71% | 66.67% | 29.07% | n/a |
| Total Trades | 7 | 9 | 313 | 1 |

The table intentionally separates two different things:

- `Archived 1m Source Window` is the exact winning result recorded in the original research repo.
- `Standalone 1m Clean Room` is the result from the self-contained implementation in this repo on the same bundled Yahoo window.
- `10-Year Daily Adapted` is a daily-bar translation of the idea, not the original intraday strategy. It fails badly, which matters.

## Strategy Overview

The core idea is simple: when a leveraged ETF such as `SOXL` starts moving far enough away from its session anchor and is still on the right side of VWAP, there is sometimes enough intraday persistence to overcome retail trading friction. The original winning setup used a one-session noise lookback, a 0.5 breakout multiplier, a 20-minute decision cadence, and next-bar execution with no overnight holding.

What makes the strategy interesting is not that it is complicated. It is the opposite. The research process started with opening range breakouts, VWAP breakouts, mean reversion systems, RSI fades, multi-timeframe momentum, and hybrid signal stacks. Most of those ideas failed on cost-aware SPY backtests. This lower-frequency momentum family only became interesting after the search widened to high-beta leveraged ETFs such as `SOXL`, `TQQQ`, and `FNGU`.

## Quick Start

```bash
git clone https://github.com/<your-account>/soxl-momentum-strategy.git
cd soxl-momentum-strategy
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python3 backtest/run_backtest.py
```

For the long-history translation:

```bash
python3 backtest/run_10yr_backtest.py
python3 backtest/run_monte_carlo.py
```

## How It Works

The intraday strategy evaluates price every 20 minutes, not every bar. At each decision point it asks:

1. Has price moved far enough from the session anchor relative to recent noise?
2. Is price on the correct side of session VWAP?
3. If yes, should the portfolio hold long, short, or stay with the prior exposure until the next decision point?

Execution is intentionally conservative:

- Signals are generated from the current bar.
- Orders are executed on the next bar open.
- Commission is 0.1% per side.
- Slippage is 0.05% per fill.
- Positions are flattened at the session close.

The full walkthrough is in [docs/strategy_deep_dive.md](/Users/max_lovinger/Documents/soxl-momentum-strategy/docs/strategy_deep_dive.md).

## Key Findings

- The strategy family did not emerge from blind parameter tuning. It emerged after a broad search across 20+ baseline intraday strategies.
- Leveraged high-beta ETFs mattered more than tiny parameter tweaks. In the archived source window, `SOXL` beat `FNGU`, which beat `TQQQ`, which all beat `QQQ` and `SPY`.
- The validated edge is narrow. It lives in a short 1-minute Yahoo window and does not naturally carry over to `5m`, `15m`, `1h`, or synthetic long-history stress tests.
- The daily-bar translation is useful as a falsification exercise. It shows that simply transplanting the idea onto long-history daily data destroys the edge.
- That failure is a result, not an inconvenience. It tells you the original signal is about intraday structure, not generic trend following.

## Honest Limitations

- The original winning sample is only a handful of trading days and only 7 trades in the source archive.
- The clean-room implementation reproduces the family and ranking, but not the exact archived source number tick-for-tick.
- The 10-year test is an adaptation that replaces VWAP with a 20-day moving average. It is not the same strategy.
- Yahoo intraday data is convenient, not institutional-grade.
- None of this repo counts as live trading validation.

More detail is in [docs/limitations_and_caveats.md](/Users/max_lovinger/Documents/soxl-momentum-strategy/docs/limitations_and_caveats.md).

## Project Structure

```text
soxl-momentum-strategy/
├── README.md
├── LICENSE
├── requirements.txt
├── pyproject.toml
├── docs/
├── src/
├── backtest/
├── results/
├── notebooks/
└── tests/
```

## Backtesting Methodology

The repo uses a custom event-driven engine. Signals are computed from bar `T`, trades execute on bar `T+1` open, and the account is capped at 100 percent notional with integer shares. The engine tracks full trade logs, applies commission and slippage on both entry and exit, and records mark-to-market equity over time.

Method details live in [docs/backtesting_methodology.md](/Users/max_lovinger/Documents/soxl-momentum-strategy/docs/backtesting_methodology.md).

## Development History

This project is the cleaned-up endpoint of a messier but more realistic research process:

- 20 baseline strategies across breakout, mean reversion, momentum, and hybrid buckets
- parameter sweeps and walk-forward style checks inside the original lab
- extension research into Concretum-style momentum ideas
- instrument sweeps that moved the focus from `SPY` to leveraged ETFs
- stress tests that showed where the idea stopped working

The full story is in [docs/development_history.md](/Users/max_lovinger/Documents/soxl-momentum-strategy/docs/development_history.md).

## Tech Stack

- Python 3.11+
- `pandas` and `numpy` for data wrangling
- `yfinance` for daily and recent intraday market data
- `requests` for optional API fallbacks
- `scipy` for supporting statistics
- `pytest` for unit tests

## Running the Backtests

```bash
python3 backtest/run_backtest.py
python3 backtest/run_instrument_comparison.py
python3 backtest/run_10yr_backtest.py
python3 backtest/run_regime_analysis.py
python3 backtest/run_monte_carlo.py
pytest
```

## Results Index

- Recent intraday results: [results/primary](/Users/max_lovinger/Documents/soxl-momentum-strategy/results/primary)
- Daily adaptation and regime outputs: [results/extended](/Users/max_lovinger/Documents/soxl-momentum-strategy/results/extended)
- Benchmark comparisons: [results/comparison](/Users/max_lovinger/Documents/soxl-momentum-strategy/results/comparison)
- Master summary: [master_results.json](/Users/max_lovinger/Documents/soxl-momentum-strategy/results/summary/master_results.json)

## License

MIT
