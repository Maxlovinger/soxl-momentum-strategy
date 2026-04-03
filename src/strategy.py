"""Standalone implementation of the leveraged ETF momentum strategy."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

import numpy as np
import pandas as pd

from src.indicators import atr, intraday_vwap, sma


StrategyMode = Literal["intraday", "daily_adapted"]


@dataclass(slots=True)
class StrategyConfig:
    """Configuration for the momentum strategy.

    The defaults mirror the recent-window intraday champion that emerged from
    the original research notebook:
    - lookback = 1 session
    - breakout_multiplier = 0.5
    - decision cadence = 20 minutes
    - VWAP confirmation on intraday data
    """

    lookback: int = 1
    breakout_multiplier: float = 0.5
    decision_cadence_minutes: int = 20
    vwap_confirmation: bool = True
    allow_short: bool = True
    start_time: str = "09:30"
    end_time: str = "15:55"
    use_protective_orders: bool = False
    atr_stop_multiplier: float = 1.0
    atr_target_multiplier: float = 2.0
    risk_fraction: float = 1.0
    fair_value_period: int = 20
    mode: StrategyMode = "intraday"


class SOXLMomentumStrategy:
    """
    Intraday momentum strategy optimized for leveraged ETFs.

    The live-tested winner in the source project used:
    - lookback = 1
    - breakout_multiplier = 0.5
    - decision_cadence_minutes = 20
    - VWAP confirmation = True

    The strategy is intentionally simple:
    1. Estimate how unusual the current move is relative to recent moves from
       the session open.
    2. Build dynamic upper and lower breakout bands.
    3. Only act on scheduled decision points.
    4. Confirm long trades above fair value and short trades below fair value.
    """

    def __init__(self, config: StrategyConfig | None = None) -> None:
        self.config = config or StrategyConfig()

    def generate_signals(self, data: pd.DataFrame) -> pd.DataFrame:
        """Generate a signal frame without lookahead bias.

        Signals are produced on the current bar, but execution always happens
        on the next bar open inside the backtester.
        """

        if self.config.mode == "daily_adapted":
            return self._generate_daily_signals(data)
        return self._generate_intraday_signals(data)

    def get_stop_loss(self, entry_price: float, atr_value: float, side: int = 1) -> float:
        """Calculate a protective ATR-based stop level for a new position."""

        distance = atr_value * self.config.atr_stop_multiplier
        return entry_price - distance if side == 1 else entry_price + distance

    def get_take_profit(self, entry_price: float, atr_value: float, side: int = 1) -> float:
        """Calculate an ATR-based take-profit level for a new position."""

        distance = atr_value * self.config.atr_target_multiplier
        return entry_price + distance if side == 1 else entry_price - distance

    def get_position_size(self, account_balance: float, stop_distance: float, entry_price: float) -> int:
        """Return whole-share position size with 100 percent max notional cap."""

        if stop_distance <= 0 or entry_price <= 0:
            return 0
        risk_budget = account_balance * self.config.risk_fraction
        shares_by_risk = risk_budget / stop_distance
        shares_by_cash = account_balance / entry_price
        return max(0, int(min(shares_by_risk, shares_by_cash)))

    def _generate_intraday_signals(self, data: pd.DataFrame) -> pd.DataFrame:
        frame = data.copy().sort_index()
        frame = frame.between_time(self.config.start_time, "16:00").copy()
        frame["session_date"] = frame.index.tz_convert("America/New_York").date
        frame["time"] = frame.index.tz_convert("America/New_York").strftime("%H:%M")
        frame["minute_from_open"] = (
            pd.to_datetime(frame["time"], format="%H:%M").dt.hour * 60
            + pd.to_datetime(frame["time"], format="%H:%M").dt.minute
            - 570
            + 1
        ).astype(int)

        frame["session_open"] = frame.groupby("session_date")["Open"].transform("first")
        frame["prev_close"] = frame.groupby("session_date")["Close"].transform("last")
        previous_session_close = frame.groupby("session_date")["Close"].last().shift(1)
        frame["prev_close"] = frame["session_date"].map(previous_session_close)
        frame["move_from_open"] = (frame["Close"] / frame["session_open"] - 1).abs()

        sigma = pd.Series(np.nan, index=frame.index, dtype=float)
        for minute in sorted(frame["minute_from_open"].unique()):
            mask = frame["minute_from_open"] == minute
            sigma.loc[mask] = frame.loc[mask, "move_from_open"].rolling(self.config.lookback).mean().shift(1)
        frame["sigma_open"] = sigma

        base_upper = frame[["session_open", "prev_close"]].max(axis=1)
        base_lower = frame[["session_open", "prev_close"]].min(axis=1)
        frame["upper_band"] = base_upper * (1 + self.config.breakout_multiplier * frame["sigma_open"])
        frame["lower_band"] = base_lower * (1 - self.config.breakout_multiplier * frame["sigma_open"])
        frame["atr"] = atr(frame, 14)
        frame["fair_value"] = intraday_vwap(frame)

        raw_signal = pd.Series(0, index=frame.index, dtype=int)
        long_condition = frame["Close"] > frame["upper_band"]
        short_condition = frame["Close"] < frame["lower_band"]

        if self.config.vwap_confirmation:
            long_condition &= frame["Close"] >= frame["fair_value"]
            short_condition &= frame["Close"] <= frame["fair_value"]
        if not self.config.allow_short:
            short_condition &= False

        raw_signal.loc[long_condition] = 1
        raw_signal.loc[short_condition] = -1

        eligible = frame["minute_from_open"] % self.config.decision_cadence_minutes == 0
        eligible &= frame["time"].between(self.config.start_time, self.config.end_time)

        exposure = pd.Series(0, index=frame.index, dtype=int)
        exposure.loc[eligible] = raw_signal.loc[eligible]
        exposure = exposure.replace(0, np.nan).ffill().fillna(0).astype(int)

        frame["signal"] = raw_signal
        frame["exposure"] = exposure
        frame["signal_strength"] = np.where(
            raw_signal > 0,
            ((frame["Close"] - frame["upper_band"]) / frame["Close"]).fillna(0.0),
            np.where(raw_signal < 0, ((frame["lower_band"] - frame["Close"]) / frame["Close"]).fillna(0.0), 0.0),
        )
        frame["bar_interval"] = "1m"
        frame["flat_at_session_end"] = True
        frame["stop_offset"] = frame["atr"] * self.config.atr_stop_multiplier
        frame["target_offset"] = frame["atr"] * self.config.atr_target_multiplier
        return frame.dropna(subset=["sigma_open"]).copy()

    def _generate_daily_signals(self, data: pd.DataFrame) -> pd.DataFrame:
        frame = data.copy().sort_index()
        frame["session_date"] = frame.index.date
        frame["atr"] = atr(frame, 14)
        frame["fair_value"] = sma(frame["Close"], self.config.fair_value_period)
        frame["prev_close"] = frame["Close"].shift(1)
        frame["atr_pct"] = frame["atr"] / frame["Close"]
        frame["daily_momentum"] = frame["Close"].pct_change(self.config.lookback)
        frame["upper_band"] = frame["prev_close"] * (1 + self.config.breakout_multiplier * frame["atr_pct"].shift(1))
        frame["lower_band"] = frame["prev_close"] * (1 - self.config.breakout_multiplier * frame["atr_pct"].shift(1))

        raw_signal = pd.Series(0, index=frame.index, dtype=int)
        threshold = self.config.breakout_multiplier * frame["atr_pct"].shift(1)
        long_condition = (frame["daily_momentum"] > threshold) & (frame["Close"] > frame["fair_value"])
        short_condition = (frame["daily_momentum"] < -threshold) & (frame["Close"] < frame["fair_value"])
        if not self.config.allow_short:
            short_condition &= False

        raw_signal.loc[long_condition] = 1
        raw_signal.loc[short_condition] = -1

        exposure = raw_signal.replace(0, np.nan).ffill().fillna(0).astype(int)
        frame["signal"] = raw_signal
        frame["exposure"] = exposure
        frame["signal_strength"] = np.where(
            raw_signal > 0,
            ((frame["Close"] - frame["upper_band"]) / frame["Close"]).fillna(0.0),
            np.where(raw_signal < 0, ((frame["lower_band"] - frame["Close"]) / frame["Close"]).fillna(0.0), 0.0),
        )
        frame["bar_interval"] = "1d"
        frame["flat_at_session_end"] = False
        frame["stop_offset"] = frame["atr"] * self.config.atr_stop_multiplier
        frame["target_offset"] = frame["atr"] * self.config.atr_target_multiplier
        return frame.dropna(subset=["upper_band", "lower_band", "fair_value", "atr", "daily_momentum"]).copy()
