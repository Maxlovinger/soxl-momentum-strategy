# Strategy Deep Dive

## Core Thesis

The original lab started from a simple observation: broad-market intraday systems on `SPY` were too efficient and too noisy after retail-style costs. Even when the signals looked sensible on charts, the realized edge was tiny. The search only became interesting when two things changed:

1. The signal family moved away from reactive indicator stacks toward price-location momentum.
2. The instrument list expanded into higher-beta leveraged ETFs such as `SOXL`, `TQQQ`, and `FNGU`.

The resulting strategy is not trying to predict every bar. It waits for price to move far enough away from its session anchor to matter, then asks whether VWAP confirms that move. If both conditions line up on a scheduled decision point, the strategy holds that direction until the next signal change or the session close.

## Exact Intraday Parameters

The archived source winner used:

- `lookback = 1`
- `breakout_multiplier = 0.5`
- `decision_cadence_minutes = 20`
- `vwap_confirmation = True`
- `allow_short = True`
- `flat_at_session_end = True`
- `commission = 0.1% per side`
- `slippage = 0.05% per fill`

Why those values:

- `lookback = 1` keeps the noise estimate extremely reactive. That sounds fragile, but it was the best-performing pocket in the source search.
- `breakout_multiplier = 0.5` sits in the middle. It is loose enough to participate but strict enough to avoid constant flipping.
- `decision_cadence = 20 minutes` mattered more than expected. Evaluating less often reduced churn without killing the directional edge.
- `VWAP confirmation` worked better as a directional filter than as a standalone trading system.

## Signal Construction

### 1. Measure the move from the session open

For each intraday bar:

- compute the absolute move from the session open
- group by minute-of-day
- estimate expected noise for that minute using a rolling mean of prior sessions

This creates a time-of-day aware noise estimate. A move that is normal at 9:50 can be abnormal at 1:30, and the strategy tries to respect that.

### 2. Build dynamic breakout bands

The strategy uses the higher of session open and previous close as the long anchor, and the lower of those two as the short anchor:

- `upper_band = base_upper * (1 + breakout_multiplier * sigma_open)`
- `lower_band = base_lower * (1 - breakout_multiplier * sigma_open)`

### 3. Confirm with fair value

On native intraday data, fair value is session VWAP:

- Longs require `Close >= VWAP`
- Shorts require `Close <= VWAP`

In the daily adaptation, VWAP is replaced by a 20-day moving average because a session VWAP concept is not meaningful on daily bars.

### 4. Only evaluate on schedule

The strategy does not react continuously. It only checks signals every 20 minutes, then carries the last valid exposure forward until the next decision point.

This low-frequency decision rule is a big part of the edge. The earlier baseline systems often overtraded.

## Entry Logic

### Long Entry

Enter long on the next bar open when:

- price is above the dynamic upper band
- price is above VWAP
- the signal is observed on a valid decision point
- the position was not already long

### Short Entry

Enter short on the next bar open when:

- price is below the dynamic lower band
- price is below VWAP
- the signal is observed on a valid decision point
- the position was not already short

## Exit Logic

The validated champion is mainly a signal-driven system:

- exit when the exposure flips the other way
- otherwise hold until the session close

The standalone class also implements ATR-based stop and take-profit helpers because those are useful for extensions and tests, but the best recent-window result did not depend on fixed protective exits.

## Stop Loss and Take Profit

The `SOXLMomentumStrategy` class exposes:

- `get_stop_loss(entry_price, atr, side)`
- `get_take_profit(entry_price, atr, side)`

They use:

- `stop = entry_price - ATR * atr_stop_multiplier` for longs
- `target = entry_price + ATR * atr_target_multiplier` for longs
- mirrored logic for shorts

In this repo, those methods are treated as optional risk rails. They are not what produced the champion result.

## Position Sizing

The default implementation caps notional at the full account and trades whole shares:

- starting capital is always `$1,000`
- no leverage is applied beyond the ETF itself
- no fractional shares
- position size is constrained by both stop distance and cash

That keeps the backtest honest for a small-account retail framing.

## Market Conditions That Help

The intraday version works best when:

- the ETF has enough realized intraday range to clear costs
- moves persist for hours, not just minutes
- fair value is sloping in the same direction as the breakout

This is why the idea looked better on `SOXL`, `FNGU`, and `TQQQ` than on `SPY`.

## Market Conditions That Hurt

It struggles when:

- the market is directionless and noisy
- a fast reversal happens right after the signal
- the time horizon changes from 1-minute structure to 5-minute or daily structure

The 10-year daily adaptation is the strongest evidence for that last point. Once the signal is translated out of intraday structure, it performs terribly.
