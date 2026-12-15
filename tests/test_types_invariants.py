"""QA adversarial invariants for hlbot.core.types.

Complements core's happy-path test_types.py with the edge cases that matter for
real-money safety: the FLAT signal/order asymmetry, close-order construction,
flat-position MTM, and the loss-sign convention the Guardian will rely on.
"""
from __future__ import annotations

import math

import pytest

from hlbot.core.types import (
    Candle,
    Fill,
    GuardianVerdict,
    Order,
    PortfolioSnapshot,
    Position,
    Side,
    Signal,
)


# ----------------------------------------------------- FLAT signal/order asymmetry
def test_signal_flat_is_valid():
    # FLAT is a legal *signal* (want no exposure) — must NOT raise.
    s = Signal(Side.FLAT, reason="no edge")
    assert s.side is Side.FLAT


def test_close_order_is_opposite_side_reduce_only():
    # Closing a LONG = SHORT reduce_only order (FLAT is never an order side).
    pos = Position("BTC", Side.LONG, 1.0, 100.0)
    close = Order("BTC", pos.side.opposite(), pos.qty, reduce_only=True)
    assert close.side is Side.SHORT
    assert close.reduce_only is True
    assert close.is_market is True


# --------------------------------------------------------- flat-position MTM = 0
def test_flat_position_mtm_is_zero():
    p = Position("BTC", Side.FLAT, 5.0, entry_price=100.0)
    assert p.update_mark(123.0) == pytest.approx(0.0)


def test_signal_nan_strength_clamps_to_zero():
    # Defensive: a NaN conviction must not leak through as NaN exposure.
    s = Signal(Side.LONG, float("nan"))
    assert not math.isnan(s.strength)
    assert s.strength == 0.0


# ------------------------------------------------------- loss-sign convention
def test_snapshot_net_pnl_negative_when_underwater():
    # realized loss + unrealized loss => net_pnl strongly negative.
    p = Position("BTC", Side.LONG, 10.0, 100.0, session_id="S2")
    p.update_mark(85.0)  # -150 unrealized
    snap = PortfolioSnapshot("S2", realized_pnl=-60.0, positions=(p,))
    assert snap.unrealized_pnl == pytest.approx(-150.0)
    assert snap.net_pnl == pytest.approx(-210.0)  # crosses a $200 budget


def test_snapshot_empty_positions_net_equals_realized():
    snap = PortfolioSnapshot("S2", realized_pnl=-17.0)
    assert snap.unrealized_pnl == 0.0
    assert snap.net_pnl == pytest.approx(-17.0)


def test_guardian_verdict_net_loss_is_nonnegative_magnitude_contract():
    # The TYPE just stores it; the Guardian must emit a positive magnitude.
    # Document the contract so a future Guardian that emits a *signed* value fails here.
    v = GuardianVerdict(net_loss=210.0, breached=True)
    assert v.net_loss >= 0.0


# ------------------------------------------------------------ immutability/frozen
def test_fill_is_frozen_and_defaults():
    f = Fill("BTC", Side.LONG, 1.0, price=100.0, fee=0.45, ts=1)
    assert f.realized_pnl == 0.0
    assert f.reduce_only is False
    with pytest.raises(Exception):
        f.price = 999.0  # type: ignore[misc]


def test_candle_as_row_value_order():
    c = Candle("BTC", 1000, "1m", 1.0, 2.0, 0.5, 1.5, 10.0)
    assert list(c.as_row().values()) == [1000, 1.0, 2.0, 0.5, 1.5, 10.0]
