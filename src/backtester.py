"""Event-driven backtester with no-lookahead execution rules."""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from src.metrics import PerformanceMetrics, calculate_metrics
from src.strategy import SOXLMomentumStrategy
from src.utils import (
    COMMISSION_RATE,
    MAX_POSITION_FRACTION,
    SLIPPAGE_RATE,
    STARTING_BALANCE,
    annualization_factor,
    interval_minutes,
)


@dataclass(slots=True)
class BacktestResult:
    """Artifacts returned by a single backtest run."""

    symbol: str
    interval: str
    strategy_name: str
    metrics: PerformanceMetrics
    trades: pd.DataFrame
    equity_curve: pd.Series
    monthly_returns: pd.Series
    yearly_returns: pd.Series


class EventDrivenBacktester:
    """Execute strategy signals on the next bar open without lookahead."""

    def __init__(self, strategy: SOXLMomentumStrategy, symbol: str, interval: str) -> None:
        self.strategy = strategy
        self.symbol = symbol
        self.interval = interval

    def run(self, data: pd.DataFrame) -> BacktestResult:
        """Run the strategy on an OHLCV data frame."""

        signal_frame = self.strategy.generate_signals(data)
        capital = STARTING_BALANCE
        trades: list[dict] = []
        equity_points: list[tuple[pd.Timestamp, float]] = []
        open_trade: dict | None = None
        bar_minutes = interval_minutes(self.interval)

        for i in range(1, len(signal_frame)):
            current = signal_frame.iloc[i]
            previous = signal_frame.iloc[i - 1]
            timestamp = signal_frame.index[i]
            is_new_session = current["session_date"] != previous["session_date"]
            session_reset = bool(previous.get("flat_at_session_end", False))
            desired_position = 0 if (is_new_session and session_reset) else int(previous["exposure"])

            if open_trade is not None and self._should_exit_due_to_signal(open_trade, desired_position):
                exit_price = self._slipped_open_price(float(current["Open"]), open_trade["side"])
                trades.append(self._close_trade(open_trade, timestamp, exit_price, "signal_flip"))
                capital += trades[-1]["pnl_dollars"]
                open_trade = None

            if open_trade is not None and self.strategy.config.use_protective_orders:
                protective_exit = self._protective_exit(open_trade, current)
                if protective_exit is not None:
                    trades.append(self._close_trade(open_trade, timestamp, protective_exit["price"], protective_exit["reason"]))
                    capital += trades[-1]["pnl_dollars"]
                    open_trade = None

            if open_trade is None and desired_position != 0:
                entry_price = self._slipped_open_price(float(current["Open"]), desired_position)
                stop_price = self.strategy.get_stop_loss(entry_price, float(previous["atr"]), desired_position)
                target_price = self.strategy.get_take_profit(entry_price, float(previous["atr"]), desired_position)
                stop_distance = abs(entry_price - stop_price)
                shares = self.strategy.get_position_size(capital * MAX_POSITION_FRACTION, stop_distance, entry_price)
                if shares > 0:
                    open_trade = {
                        "entry_time": timestamp,
                        "entry_price": entry_price,
                        "side": desired_position,
                        "shares": shares,
                        "signal_strength": float(previous.get("signal_strength", 0.0)),
                        "fair_value_at_entry": float(previous.get("fair_value", float("nan"))),
                        "stop_price": stop_price,
                        "target_price": target_price,
                        "entry_commission": entry_price * shares * COMMISSION_RATE,
                        "entry_reason": int(previous.get("signal", 0)),
                        "bars_held": 0,
                    }

            if open_trade is not None:
                open_trade["bars_held"] += 1
                mark_to_market = self._mark_to_market(open_trade, float(current["Close"]))
                equity_points.append((timestamp, capital + mark_to_market))
            else:
                equity_points.append((timestamp, capital))

            if open_trade is not None and bool(current.get("flat_at_session_end", False)):
                next_timestamp = signal_frame.index[i + 1] if i + 1 < len(signal_frame) else None
                is_last_bar_of_session = next_timestamp is None or timestamp.date() != next_timestamp.date()
                if is_last_bar_of_session:
                    trades.append(self._close_trade(open_trade, timestamp, float(current["Close"]), "session_close"))
                    capital += trades[-1]["pnl_dollars"]
                    open_trade = None

        if open_trade is not None:
            last_ts = signal_frame.index[-1]
            last_close = float(signal_frame["Close"].iloc[-1])
            trades.append(self._close_trade(open_trade, last_ts, last_close, "final_close"))
            capital += trades[-1]["pnl_dollars"]

        equity_curve = pd.Series({ts: value for ts, value in equity_points}).sort_index()
        if equity_curve.empty:
            equity_curve = pd.Series([STARTING_BALANCE], index=[signal_frame.index[-1]])

        trades_df = pd.DataFrame(trades)
        metrics = calculate_metrics(
            equity_curve=equity_curve,
            trades=trades_df,
            starting_balance=STARTING_BALANCE,
            annualization_factor=annualization_factor(self.interval),
        )
        monthly_returns = equity_curve.resample("ME").last().pct_change().fillna(0.0)
        yearly_returns = equity_curve.resample("YE").last().pct_change().fillna(0.0)
        return BacktestResult(
            symbol=self.symbol,
            interval=self.interval,
            strategy_name=self.strategy.__class__.__name__,
            metrics=metrics,
            trades=trades_df,
            equity_curve=equity_curve,
            monthly_returns=monthly_returns,
            yearly_returns=yearly_returns,
        )

    def _should_exit_due_to_signal(self, trade: dict, desired_position: int) -> bool:
        return desired_position != trade["side"]

    def _protective_exit(self, trade: dict, current: pd.Series) -> dict | None:
        if trade["side"] == 1:
            if float(current["Low"]) <= trade["stop_price"]:
                return {"price": trade["stop_price"] * (1 - SLIPPAGE_RATE), "reason": "stop_loss"}
            if float(current["High"]) >= trade["target_price"]:
                return {"price": trade["target_price"] * (1 - SLIPPAGE_RATE), "reason": "take_profit"}
        else:
            if float(current["High"]) >= trade["stop_price"]:
                return {"price": trade["stop_price"] * (1 + SLIPPAGE_RATE), "reason": "stop_loss"}
            if float(current["Low"]) <= trade["target_price"]:
                return {"price": trade["target_price"] * (1 + SLIPPAGE_RATE), "reason": "take_profit"}
        return None

    def _slipped_open_price(self, open_price: float, side: int) -> float:
        return open_price * (1 + SLIPPAGE_RATE if side == 1 else 1 - SLIPPAGE_RATE)

    def _mark_to_market(self, trade: dict, close_price: float) -> float:
        if trade["side"] == 1:
            return (close_price - trade["entry_price"]) * trade["shares"]
        return (trade["entry_price"] - close_price) * trade["shares"]

    def _close_trade(self, trade: dict, exit_time: pd.Timestamp, exit_price: float, reason: str) -> dict:
        gross = (
            (exit_price - trade["entry_price"]) * trade["shares"]
            if trade["side"] == 1
            else (trade["entry_price"] - exit_price) * trade["shares"]
        )
        exit_commission = exit_price * trade["shares"] * COMMISSION_RATE
        pnl_dollars = gross - trade["entry_commission"] - exit_commission
        notional = trade["entry_price"] * trade["shares"]
        return {
            "entry_time": trade["entry_time"].isoformat(),
            "exit_time": exit_time.isoformat(),
            "entry_price": round(float(trade["entry_price"]), 6),
            "exit_price": round(float(exit_price), 6),
            "side": "long" if trade["side"] == 1 else "short",
            "shares": int(trade["shares"]),
            "pnl_dollars": round(float(pnl_dollars), 6),
            "pnl_percent": round(float(pnl_dollars / notional), 6) if notional else 0.0,
            "duration_minutes": int(trade["bars_held"] * interval_minutes(self.interval)),
            "signal_strength": round(float(trade["signal_strength"]), 6),
            "fair_value_at_entry": round(float(trade["fair_value_at_entry"]), 6),
            "reason": reason,
            "signal_triggered": int(trade["entry_reason"]),
        }
