# Full Results

## Recent 1-Minute Results

### Archived Source Window

These are the exact winning numbers recorded in the original `day-trading-lab` repo on the cached Yahoo validation window.

| Instrument | Final Balance | Return % | Sharpe | Max DD | Win Rate | Trades |
|------------|---------------|----------|--------|--------|----------|--------|
| SOXL | $1,425.87 | 42.59% | 7.4392 | 10.06% | 85.71% | 7 |
| FNGU | $1,314.43 | 31.44% | 8.6143 | 5.30% | 85.71% | 7 |
| TQQQ | $1,233.89 | 23.39% | 8.3482 | 4.76% | 85.71% | 7 |
| Basket (TQQQ + SOXL + FNGU) | $1,324.73 | 32.47% | 1.03 | 4.70% | n/a | n/a |

### Standalone Clean-Room Reproduction

These come from the self-contained code in this repo on the bundled validation slice.

| Instrument | Final Balance | Return % | Sharpe | Max DD | Win Rate | Trades |
|------------|---------------|----------|--------|--------|----------|--------|
| SOXL | $1,381.89 | 38.19% | 13.6859 | 10.00% | 66.67% | 9 |
| FNGU | $1,315.59 | 31.56% | 18.0143 | 5.30% | 85.71% | 7 |
| TQQQ | $1,216.34 | 21.63% | 15.0952 | 4.69% | 66.67% | 9 |
| Basket (TQQQ + SOXL + FNGU) | $1,304.61 | 30.46% | n/a | 4.68% | n/a | n/a |

## 10-Year Daily Adapted Result

| Metric | Value |
|--------|-------|
| Final Balance | $19.58 |
| Total Return | -98.04% |
| CAGR | -21.82% |
| Sharpe | -0.1349 |
| Sortino | -0.2190 |
| Max Drawdown | 98.83% |
| Win Rate | 29.07% |
| Profit Factor | 0.6989 |
| Total Trades | 313 |

This is not the original intraday strategy. It is the daily adaptation described in the methodology document. It failed badly.

## Daily Benchmarks

| Instrument | Final Balance | Total Return | CAGR | Max Drawdown |
|------------|---------------|--------------|------|--------------|
| SOXL Buy and Hold | $79,863.74 | 7,886.37% | 31.36% | 90.51% |
| TQQQ Buy and Hold | $200,345.86 | 19,934.59% | 38.88% | 81.75% |
| QQQ Buy and Hold | $11,456.16 | 1,045.62% | 9.43% | 82.96% |
| SPY Buy and Hold | $14,926.43 | 1,392.64% | 8.49% | 56.47% |

## Regime Breakdown for Daily Adaptation

| Regime | Trades | Total PnL | Avg PnL | Win Rate |
|--------|--------|-----------|---------|----------|
| trending_down_high_vol | 128 | -$518.00 | -$4.05 | 37.50% |
| trending_up_high_vol | 185 | -$462.42 | -$2.50 | 23.24% |

The adaptation lost money in both regimes it actually traded.

## Monte Carlo on Daily Adaptation

| Metric | Value |
|--------|-------|
| Simulations | 10,000 |
| Median Final Balance | $15.57 |
| 5th Percentile | $0.36 |
| 95th Percentile | $837.73 |
| Probability of Profit | 4.34% |
| Probability of >20% Return | 3.80% |

## Monthly Return Heatmap Table

The native intraday validation window only spans late March and early April 2026, so the monthly table is small by design.

| Year | Mar | Apr |
|------|-----|-----|
| 2026 SOXL Clean Room | 0.00% | 15.94% |
| 2026 TQQQ Clean Room | 0.00% | 6.46% |
| 2026 FNGU Clean Room | 0.00% | 8.54% |

## Trade-Level Statistics

### SOXL Clean-Room Intraday

| Metric | Value |
|--------|-------|
| Total Trades | 9 |
| Avg Winner | $81.74 |
| Avg Loser | -$37.05 |
| Best Trade | $147.56 |
| Worst Trade | -$80.86 |
| Avg Trade Duration | 296.56 minutes |
| Max Consecutive Losses | 2 |
| Expectancy per Trade | $42.14 |

The machine-readable rollup is in [master_results.json](/Users/max_lovinger/Documents/soxl-momentum-strategy/results/summary/master_results.json).
