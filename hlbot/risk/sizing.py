"""Position sizing + stop/target math — pure functions (spec §2.3 RiskManager).

Kept separate from ``manager.py`` so the arithmetic is unit-testable in isolation
and deterministic (no state, no I/O). All money in quote currency; all percents
are whole-number percents from config (e.g. ``1.5`` == 1.5%).
"""
from __future__ import annotations

from hlbot.core.types import Side


def position_size_from_stop(
    equity: float,
    entry_price: float,
    stop_distance: float,
    *,
    risk_per_trade_pct: float,
    max_leverage: float,
    strength: float = 1.0,
) -> float:
    """Risk-based quantity from an **absolute** stop distance, capped by leverage.

    Sizes so that hitting the stop loses ~``risk_per_trade_pct`` of equity:
    ``qty = (equity * risk% * strength) / stop_distance``. This is the general form
    used by the SMC seam (decision #016) where the strategy supplies an explicit SL
    at an arbitrary distance — risk stays pinned to the config %, never the
    strategy's choosing. Then clamped so notional <= ``equity * max_leverage`` (the
    cap that stops a *tight* SL from inflating size). Returns ``0.0`` for degenerate
    inputs (non-positive equity / entry / stop distance).
    """
    if equity <= 0 or entry_price <= 0 or stop_distance <= 0:
        return 0.0
    strength = min(1.0, max(0.0, float(strength)))
    risk_amount = equity * (risk_per_trade_pct / 100.0) * strength
    qty = risk_amount / stop_distance
    # Leverage cap: never let notional exceed equity * max_leverage.
    max_qty = (equity * max_leverage) / entry_price
    return min(qty, max_qty)


def position_size(
    equity: float,
    price: float,
    *,
    risk_per_trade_pct: float,
    stop_loss_pct: float,
    max_leverage: float,
    strength: float = 1.0,
) -> float:
    """Risk-based quantity from a **percent** stop (config path), capped by leverage.

    Thin wrapper over :func:`position_size_from_stop` with
    ``stop_distance = price * stop_loss_pct/100``.
    """
    if stop_loss_pct <= 0:
        return 0.0
    stop_distance = price * (stop_loss_pct / 100.0)
    return position_size_from_stop(
        equity, price, stop_distance,
        risk_per_trade_pct=risk_per_trade_pct, max_leverage=max_leverage, strength=strength,
    )


def stop_levels(
    price: float,
    side: Side,
    *,
    stop_loss_pct: float,
    take_profit_pct: float,
) -> tuple[float, float]:
    """Absolute (stop_loss, take_profit) prices for an entry at ``price``.

    LONG stops below / targets above; SHORT is mirrored. ``Side.FLAT`` is invalid.
    """
    if side is Side.LONG:
        sl = price * (1.0 - stop_loss_pct / 100.0)
        tp = price * (1.0 + take_profit_pct / 100.0)
    elif side is Side.SHORT:
        sl = price * (1.0 + stop_loss_pct / 100.0)
        tp = price * (1.0 - take_profit_pct / 100.0)
    else:
        raise ValueError("stop_levels: side must be LONG or SHORT, not FLAT")
    return sl, tp
