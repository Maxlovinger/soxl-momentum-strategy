# Future Work

## What I Would Do Next

- Paper trade the native intraday strategy for 1 to 3 months before trusting the backtest.
- Replace Yahoo intraday data with a better source such as Interactive Brokers, Polygon premium, or another exchange-quality feed.
- Run the exact 1-minute logic over a much longer sample instead of relying on a short validation slice.
- Add a regime filter so the strategy only trades when realized intraday range and directional persistence are favorable.
- Test portfolio-level capital allocation across `SOXL`, `FNGU`, `TQQQ`, and possibly futures proxies.
- Add execution logic such as volume caps, limit-order simulation, and spread-aware entry handling.
- Explore parameter adaptation based on realized volatility rather than a fixed 20-minute cadence.
- Investigate whether options or inverse ETF overlays reduce drawdown without killing the edge.

## What I Would Not Do Next

- I would not claim the daily-adapted version is investable.
- I would not keep tuning the daily adaptation hoping it magically becomes the original strategy.
- I would not trust the native intraday result as production-ready without a longer premium dataset.
