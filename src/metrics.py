"""Performance metric calculations for strategy backtests."""

from __future__ import annotations

from dataclasses import asdict, dataclass

import numpy as np
import pandas as pd

from src.indicators import max_drawdown
from src.utils import RISK_FREE_RATE


@dataclass(slots=True)
class PerformanceMetrics:
    """Container for summary statistics."""

    total_return_pct: float
    total_return_dollars: float
    final_account_balance: float
    cagr: float
    sharpe: float
    sortino: float
    max_drawdown_pct: float
    max_drawdown_dollars: float
    win_rate: float
    profit_factor: float
    avg_winner: float
    avg_loser: float
    best_trade: float
    worst_trade: float
    avg_trade_duration_minutes: float
    max_consecutive_losses: int
    expectancy_per_trade: float
    total_trades: int
    risk_reward_ratio: float

    def to_dict(self) -> dict:
        return asdict(self)


def calculate_metrics(
    equity_curve: pd.Series,
    trades: pd.DataFrame,
    starting_balance: float,
    annualization_factor: int,
) -> PerformanceMetrics:
    """Calculate the full project metric suite."""

    returns = equity_curve.pct_change().fillna(0.0)
    volatility = returns.std() * np.sqrt(annualization_factor)
    downside = returns.where(returns < 0, 0.0).std() * np.sqrt(annualization_factor)
    excess_mean = returns.mean() - (RISK_FREE_RATE / annualization_factor)
    sharpe = (excess_mean * annualization_factor / volatility) if volatility else 0.0
    sortino = (excess_mean * annualization_factor / downside) if downside else 0.0

    total_return_dollars = float(equity_curve.iloc[-1] - starting_balance)
    total_return_pct = total_return_dollars / starting_balance if starting_balance else 0.0
    elapsed_days = max((equity_curve.index[-1] - equity_curve.index[0]).days, 1) if len(equity_curve) > 1 else 1
    cagr = (equity_curve.iloc[-1] / starting_balance) ** (365.25 / elapsed_days) - 1 if elapsed_days > 0 else 0.0
    max_dd_pct, max_dd_dollars = max_drawdown(equity_curve)

    if trades.empty:
        return PerformanceMetrics(
            total_return_pct=round(total_return_pct, 4),
            total_return_dollars=round(total_return_dollars, 2),
            final_account_balance=round(float(equity_curve.iloc[-1]), 2),
            cagr=round(float(cagr), 4),
            sharpe=round(float(sharpe), 4),
            sortino=round(float(sortino), 4),
            max_drawdown_pct=round(float(max_dd_pct), 4),
            max_drawdown_dollars=round(float(max_dd_dollars), 2),
            win_rate=0.0,
            profit_factor=0.0,
            avg_winner=0.0,
            avg_loser=0.0,
            best_trade=0.0,
            worst_trade=0.0,
            avg_trade_duration_minutes=0.0,
            max_consecutive_losses=0,
            expectancy_per_trade=0.0,
            total_trades=0,
            risk_reward_ratio=0.0,
        )

    winners = trades.loc[trades["pnl_dollars"] > 0, "pnl_dollars"]
    losers = trades.loc[trades["pnl_dollars"] < 0, "pnl_dollars"]
    profit_factor = winners.sum() / abs(losers.sum()) if not losers.empty else float("inf")
    risk_reward = winners.mean() / abs(losers.mean()) if (not winners.empty and not losers.empty) else 0.0

    return PerformanceMetrics(
        total_return_pct=round(total_return_pct, 4),
        total_return_dollars=round(total_return_dollars, 2),
        final_account_balance=round(float(equity_curve.iloc[-1]), 2),
        cagr=round(float(cagr), 4),
        sharpe=round(float(sharpe), 4),
        sortino=round(float(sortino), 4),
        max_drawdown_pct=round(float(max_dd_pct), 4),
        max_drawdown_dollars=round(float(max_dd_dollars), 2),
        win_rate=round(float((trades["pnl_dollars"] > 0).mean()), 4),
        profit_factor=round(float(profit_factor), 4) if np.isfinite(profit_factor) else 999.0,
        avg_winner=round(float(winners.mean()) if not winners.empty else 0.0, 2),
        avg_loser=round(float(losers.mean()) if not losers.empty else 0.0, 2),
        best_trade=round(float(trades["pnl_dollars"].max()), 2),
        worst_trade=round(float(trades["pnl_dollars"].min()), 2),
        avg_trade_duration_minutes=round(float(trades["duration_minutes"].mean()), 2),
        max_consecutive_losses=_max_consecutive_losses(trades["pnl_dollars"]),
        expectancy_per_trade=round(float(trades["pnl_dollars"].mean()), 2),
        total_trades=int(len(trades)),
        risk_reward_ratio=round(float(risk_reward), 4),
    )


def _max_consecutive_losses(pnl: pd.Series) -> int:
    """Return the worst consecutive losing streak in a trade series."""

    streak = best = 0
    for value in pnl:
        if value < 0:
            streak += 1
            best = max(best, streak)
        else:
            streak = 0
    return best

