# Backtesting Methodology

## Engine

This repo uses a custom event-driven backtester in [src/backtester.py](/Users/max_lovinger/Documents/soxl-momentum-strategy/src/backtester.py).

Execution rules:

- signals are generated from bar `T`
- trades execute on bar `T+1` open
- commission is applied on entry and exit
- slippage is applied on entry and exit
- positions are capped at 100 percent of account notional
- integer shares only
- the native intraday strategy is flat at the end of each session

That last rule matters. The edge being documented here is an intraday idea, not an overnight swing system.

## Data Sources

Primary source:

- [`yfinance`](https://github.com/ranaroussi/yfinance) for daily history and recent intraday bars

Optional fallbacks implemented in `src/data_fetcher.py`:

- [Alpha Vantage TIME_SERIES_INTRADAY](https://www.alphavantage.co/documentation/)
- [Polygon aggregates API](https://polygon.io/docs/stocks/get_v2_aggs_ticker__stocksTicker__range__multiplier___timespan___from___to)
- [Twelve Data time series API](https://twelvedata.com/docs)

Why the results split the way they do:

- the archived source-window results use the cached Yahoo 1-minute validation slice from the original research repo
- the daily-adapted 10-year test uses fresh daily OHLCV from `yfinance`

## Cost Assumptions

Every backtest uses:

- starting balance: `$1,000`
- commission: `0.1%` per side
- slippage: `0.05%` per fill

Those assumptions are intentionally tougher than a toy backtest. They are still simplified, but they are high enough to punish overtrading.

## Preventing Lookahead Bias

The no-lookahead rule is enforced at the engine level:

- the strategy computes exposure on the current bar
- the backtester reads `previous["exposure"]`
- orders are filled on `current["Open"]`

In other words, no trade is allowed to fill on the same bar that created the signal.

For the intraday strategy, there is an additional session reset:

- exposure can persist between decision points inside a session
- exposure does not carry through the overnight close

## 10-Year Daily Adaptation

The long-history test is explicitly an adaptation, not the original strategy.

Changes made:

- 1-minute momentum becomes 1-day momentum
- VWAP becomes a 20-day moving average as a fair-value proxy
- ATR is used to scale the daily threshold
- decisions happen once per daily close

Why do this at all if it is not the same strategy?

- because the original data window is too short for long-horizon confidence
- because a failed adaptation is still valuable information
- because it helps separate "intraday structure edge" from "generic momentum edge"

The adapted result is strongly negative. That is an important finding, not a side note.

## In-Sample and Out-of-Sample Framing

This repo is not pretending to have a clean institutional train-test split. Instead it uses two complementary views:

- a short validated intraday window where the exact strategy logic is meaningful
- a long daily-adapted window that stress-tests the core idea

That is less elegant than a premium intraday dataset, but more honest than extrapolating a one-week 1-minute result into a decade.

## Monte Carlo Methodology

Monte Carlo is based on the actual trade-level returns from the daily adaptation:

- sample trades with replacement 10,000 times
- keep the same number of trades per simulation
- compound from a `$1,000` starting balance

The output is not meant to certify robustness. It is there to show how ugly the return distribution becomes once the daily adaptation is allowed to vary.

## Software Versions

Pinned in `requirements.txt`:

- `numpy==2.2.4`
- `pandas==2.2.3`
- `pytest==8.3.5`
- `requests==2.32.3`
- `scipy==1.15.2`
- `yfinance==0.2.54`
