# Development History

## Phase 1 - Broad Baseline Search

The original research did not start with the final strategy. It started with a very standard day-trading wishlist:

- Opening Range Breakout 5-minute
- Opening Range Breakout 15-minute
- VWAP Breakout
- Donchian Breakout
- Bollinger Squeeze Breakout
- VWAP Bounce
- Bollinger Mean Reversion
- RSI Oversold Bounce
- Z-Score Mean Reversion
- Keltner Mean Reversion
- EMA Scalp
- MACD Histogram Momentum
- Triple EMA System
- ADX Breakout
- Parabolic SAR Trend
- VWAP + RSI + Volume
- Multi-Timeframe Momentum
- Support/Resistance Breakout
- Gap and Go
- Volatility Contraction Pattern

The result was not glamorous. Most of those systems lost money on `SPY` after commission and slippage.

## Phase 2 - Failed Optimization of Weak Ideas

There were parameter sweeps and small structural tweaks, but the big lesson was simple:

- a weak idea stays weak after tuning
- the problem was not just parameters
- the problem was the signal family and the instrument choice

## Phase 3 - Extension Research

The research widened into Concretum-style momentum logic:

- dynamic intraday noise bands
- session-relative price location
- VWAP confirmation
- lower-frequency decision timing

This was the first point where the lab found a genuinely profitable pocket.

## Phase 4 - Instrument Rotation

Once the momentum family was working, the instrument question became more important than tiny hyperparameter changes.

Archived source-window ranking:

1. `SOXL` - 42.59%
2. `FNGU` - 31.44%
3. `TQQQ` - 23.39%
4. `SQQQ` - 22.38%
5. `TNA` - 20.44%

That was the clearest signal in the whole project. The idea preferred high-beta leveraged ETFs.

## Phase 5 - Stress Testing

This is the phase that made the final story honest.

The exact `TQQQ` 1-minute winner from the source lab:

- stayed strong on the recent 1-minute sample
- took zero trades on `5m`
- took zero trades on `15m`
- took zero trades on `1h`
- took zero trades on synthetic long-history `15m`

That does not kill the idea, but it does narrow the claim. The signal is about specific intraday structure, not a universal trend rule.

## Why This Repo Exists

The original lab was useful but broad. This repository is the opposite:

- one strategy family
- one clean-room implementation
- one place to document what worked
- one place to document what did not

The point is not to hide the dead ends. The dead ends are part of why the final direction is credible.
