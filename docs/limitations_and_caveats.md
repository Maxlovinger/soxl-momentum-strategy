# Limitations and Caveats

## The Short Version

The native intraday result is promising, but it is not robust enough to market as a proven production strategy.

## Specific Caveats

- The original winning 1-minute window is very short. In the source archive, the headline `SOXL` result is only 7 trades.
- The clean-room implementation in this repo reproduces the same general ranking, but not the exact archived return tick-for-tick.
- The strategy did not generalize to `5m`, `15m`, `1h`, or synthetic long-history stress tests in the original lab.
- The 10-year result in this repo is from a daily-bar adaptation, not the original 1-minute strategy.
- That daily adaptation performs terribly. This is strong evidence that the edge depends on intraday structure.
- `SOXL` is a 3x leveraged ETF. Long-horizon behavior is heavily path-dependent and subject to volatility drag.
- Yahoo Finance intraday data is convenient but not premium execution data.
- Real live fills can be worse than the assumed 0.05% slippage, especially during fast moves.
- There is no paper-trading or live-trading validation in this repo.
- Survivorship bias still exists at the instrument level because the work is focused on instruments that exist today and were chosen after research.

## Why Keep a Failing 10-Year Test?

Because deleting it would be misleading.

If a strategy only looks good on a tiny intraday window, the right next step is not to bury the uncomfortable evidence. It is to show the uncomfortable evidence clearly and explain what it means.

Here, it means:

- the intraday idea may be exploiting a short-lived microstructure pattern
- the edge may be real but narrow
- the daily translation is not a valid long-only investment strategy

That is still a useful result.
