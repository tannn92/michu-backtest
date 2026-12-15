"""Tests for the shared value types (hlbot.core.types)."""
from __future__ import annotations

import pytest

from hlbot.core.types import (
    OHLCV_COLUMNS,
    Candle,
    Fill,
    GuardianAction,
    GuardianVerdict,
    Order,
    PortfolioSnapshot,
    Position,
    Side,
    Signal,
)


def test_side_sign_and_opposite():
    assert Side.LONG.sign == 1
    assert Side.SHORT.sign == -1
    assert Side.FLAT.sign == 0
    assert Side.LONG.opposite() is Side.SHORT
    assert Side.SHORT.opposite() is Side.LONG
    assert Side.FLAT.opposite() is Side.FLAT


def test_ohlcv_columns_constant():
    assert OHLCV_COLUMNS == ["ts", "open", "high", "low", "close", "volume"]


def test_candle_as_row_matches_columns():
    c = Candle("BTC", 1000, "1m", 1.0, 2.0, 0.5, 1.5, 10.0)
    assert list(c.as_row().keys()) == OHLCV_COLUMNS[: ]  # ts..volume in order


def test_candle_is_frozen():
    c = Candle("BTC", 1000, "1m", 1.0, 2.0, 0.5, 1.5, 10.0)
    with pytest.raises(Exception):
        c.close = 99.0  # type: ignore[misc]


@pytest.mark.parametrize(
    "raw,expected",
    [(-0.5, 0.0), (0.0, 0.0), (0.3, 0.3), (1.0, 1.0), (2.5, 1.0)],
)
def test_signal_strength_clamped(raw, expected):
    assert Signal(Side.LONG, raw).strength == expected


def test_signal_optional_levels_default_none_backward_compat():
    # SMC seam (decision #016): new fields default None -> old behaviour intact.
    s = Signal(Side.LONG)
    assert s.stop_loss is None
    assert s.take_profit is None
    assert s.limit_price is None


def test_signal_carries_suggested_levels():
    s = Signal(Side.LONG, 0.8, "sweep", stop_loss=95.0, take_profit=110.0, limit_price=99.5)
    assert (s.stop_loss, s.take_profit, s.limit_price) == (95.0, 110.0, 99.5)
    assert s.strength == 0.8


@pytest.mark.parametrize("field", ["stop_loss", "take_profit", "limit_price"])
@pytest.mark.parametrize("bad", [0.0, -1.0])
def test_signal_rejects_nonpositive_levels(field, bad):
    with pytest.raises(ValueError):
        Signal(Side.LONG, **{field: bad})


def test_order_rejects_flat():
    with pytest.raises(ValueError):
        Order("BTC", Side.FLAT, 1.0)


def test_order_rejects_nonpositive_qty():
    with pytest.raises(ValueError):
        Order("BTC", Side.LONG, 0.0)
    with pytest.raises(ValueError):
        Order("BTC", Side.LONG, -1.0)


def test_order_market_vs_limit():
    assert Order("BTC", Side.LONG, 1.0).is_market is True
    assert Order("BTC", Side.LONG, 1.0, price=100.0).is_market is False


def test_position_update_mark_long_and_short():
    long = Position("BTC", Side.LONG, 2.0, entry_price=100.0)
    assert long.update_mark(110.0) == pytest.approx(20.0)  # (110-100)*2
    assert long.unrealized_pnl == pytest.approx(20.0)
    assert long.mark_price == 110.0

    short = Position("BTC", Side.SHORT, 2.0, entry_price=100.0)
    assert short.update_mark(110.0) == pytest.approx(-20.0)  # short loses


def test_fill_rejects_negative_fee():
    with pytest.raises(ValueError):
        Fill("BTC", Side.LONG, 1.0, price=100.0, fee=-0.1, ts=1)


def test_portfolio_snapshot_aggregates_mtm():
    p1 = Position("BTC", Side.LONG, 1.0, 100.0, session_id="S2")
    p1.update_mark(90.0)  # -10
    p2 = Position("ETH", Side.SHORT, 2.0, 50.0, session_id="S2")
    p2.update_mark(45.0)  # +10
    snap = PortfolioSnapshot(session_id="S2", realized_pnl=-5.0, positions=(p1, p2))
    assert snap.unrealized_pnl == pytest.approx(0.0)
    assert snap.net_pnl == pytest.approx(-5.0)


def test_guardian_verdict_defaults_and_actions():
    v = GuardianVerdict(net_loss=0.0, breached=False)
    assert v.actions == ()
    breached = GuardianVerdict(
        net_loss=250.0,
        breached=True,
        actions=(GuardianAction.CANCEL_SESSION, GuardianAction.CLOSE_SESSION, GuardianAction.SAFE_HALT),
    )
    assert breached.breached
    assert GuardianAction.SAFE_HALT in breached.actions
