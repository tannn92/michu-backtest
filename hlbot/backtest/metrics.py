"""Backtest performance metrics.

Pure functions over an *equity curve* (mark-to-market equity per bar) and a list
of realized per-trade PnLs. No dependency on the shared value types, so this is
safe to build while the type/ABC consensus is still open.

Conventions
-----------
- ``max_drawdown`` returns a positive fraction (0.25 == 25% peak-to-trough).
- ``sharpe`` uses the sample std (ddof=1) and annualizes by ``sqrt(periods)``.
  Risk-free rate is assumed 0 (crypto, 24/7). Returns 0.0 when undefined.
- ``profit_factor`` = gross_profit / gross_loss; ``inf`` if no losing trades,
  ``0.0`` if there are no trades at all.
"""
from __future__ import annotations

import math
from dataclasses import asdict, dataclass

# Crypto trades 24/7 -> bars per year derived from the base timeframe.
_MINUTES_PER_YEAR = 365 * 24 * 60  # 525_600
_TIMEFRAME_MINUTES = {
    "1m": 1, "3m": 3, "5m": 5, "15m": 15, "30m": 30,
    "1h": 60, "2h": 120, "4h": 240, "1d": 1440,
}


def periods_per_year(timeframe: str) -> float:
    """Number of `timeframe` bars in a (24/7) year."""
    try:
        minutes = _TIMEFRAME_MINUTES[timeframe]
    except KeyError as exc:
        raise ValueError(f"unknown timeframe: {timeframe!r}") from exc
    return _MINUTES_PER_YEAR / minutes


def returns_from_equity(equity_curve: list[float]) -> list[float]:
    """Per-bar simple returns from an equity curve."""
    if len(equity_curve) < 2:
        return []
    out = []
    for prev, cur in zip(equity_curve, equity_curve[1:]):
        out.append((cur - prev) / prev if prev else 0.0)
    return out


def max_drawdown(equity_curve: list[float]) -> float:
    """Largest peak-to-trough drop as a positive fraction of the peak."""
    if len(equity_curve) < 2:
        return 0.0
    peak = equity_curve[0]
    worst = 0.0
    for v in equity_curve:
        if v > peak:
            peak = v
        if peak > 0:
            dd = (peak - v) / peak
            if dd > worst:
                worst = dd
    return worst


def win_rate(trade_pnls: list[float]) -> float:
    if not trade_pnls:
        return 0.0
    wins = sum(1 for p in trade_pnls if p > 0)
    return wins / len(trade_pnls)


def profit_factor(trade_pnls: list[float]) -> float:
    if not trade_pnls:
        return 0.0
    gross_profit = sum(p for p in trade_pnls if p > 0)
    gross_loss = -sum(p for p in trade_pnls if p < 0)
    if gross_loss == 0:
        return math.inf
    return gross_profit / gross_loss


def expectancy(trade_pnls: list[float]) -> float:
    """Mean PnL per trade."""
    if not trade_pnls:
        return 0.0
    return sum(trade_pnls) / len(trade_pnls)


def sharpe(returns: list[float], periods_per_year: float) -> float:
    """Annualized Sharpe ratio (rf=0). 0.0 when undefined (n<2 or zero std)."""
    n = len(returns)
    if n < 2:
        return 0.0
    mean = sum(returns) / n
    var = sum((r - mean) ** 2 for r in returns) / (n - 1)  # sample, ddof=1
    std = math.sqrt(var)
    # Treat a (numerically) constant return series as zero-variance -> undefined.
    if std <= abs(mean) * 1e-9:
        return 0.0
    return (mean / std) * math.sqrt(periods_per_year)


def sharpe_per_period(returns: list[float]) -> float:
    """Per-period (NON-annualized) Sharpe ratio (rf=0). 0.0 when undefined.

    The Probabilistic/Deflated Sharpe framework (``hlbot.backtest.deflated_sharpe``
    — the canonical research-gate impl) works on the raw per-observation Sharpe, so
    this is intentionally *not* annualized like :func:`sharpe`."""
    n = len(returns)
    if n < 2:
        return 0.0
    mean = sum(returns) / n
    var = sum((r - mean) ** 2 for r in returns) / (n - 1)  # sample, ddof=1
    std = math.sqrt(var)
    if std <= abs(mean) * 1e-9:
        return 0.0
    return mean / std


@dataclass(frozen=True)
class Metrics:
    start_equity: float
    final_equity: float
    total_return: float
    num_trades: int
    win_rate: float
    profit_factor: float
    expectancy: float
    max_drawdown: float
    sharpe: float

    def as_dict(self) -> dict:
        return asdict(self)


def compute_metrics(
    equity_curve: list[float],
    trade_pnls: list[float],
    timeframe: str,
) -> Metrics:
    """Aggregate a backtest run into a `Metrics` summary."""
    start = equity_curve[0] if equity_curve else 0.0
    final = equity_curve[-1] if equity_curve else 0.0
    total_return = (final - start) / start if start else 0.0
    rets = returns_from_equity(equity_curve)
    return Metrics(
        start_equity=start,
        final_equity=final,
        total_return=total_return,
        num_trades=len(trade_pnls),
        win_rate=win_rate(trade_pnls),
        profit_factor=profit_factor(trade_pnls),
        expectancy=expectancy(trade_pnls),
        max_drawdown=max_drawdown(equity_curve),
        sharpe=sharpe(rets, periods_per_year(timeframe)),
    )
