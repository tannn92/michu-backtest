"""Tests for the RSI mean-reversion strategy (TASK-006, PM/Quant).

Deterministic, no engine: a monotonic decline drives RSI->~0 (oversold) and a
rise drives RSI->~100 (overbought); position-aware exit/hold is checked by
seeding a Context with an open position.
"""
from __future__ import annotations

import pytest

from hlbot.core.strategy import Context
from hlbot.core.types import Candle, Position, Side
from hlbot.strategies.mean_reversion import MeanReversionStrategy


def _candles(closes, symbol="BTC"):
    return [
        Candle(symbol, i * 60_000, "1m", c, c, c, c, 1.0)
        for i, c in enumerate(closes)
    ]


def _decide(strat, closes, pos=None):
    candles = _candles(closes)
    positions = {"BTC": pos} if pos else None
    ctx = Context.from_candles(candles, positions=positions)
    return strat.on_bar(candles[-1], ctx)


def test_warmup_returns_flat():
    sig = _decide(MeanReversionStrategy(), [100.0, 99.0, 98.0])
    assert sig.side is Side.FLAT
    assert sig.reason == "warmup"


def test_oversold_goes_long_from_flat():
    # Monotonic decline -> RSI ~0 (< rsi_buy 30) -> fade long.
    sig = _decide(MeanReversionStrategy(), [100.0 - i for i in range(30)])
    assert sig.side is Side.LONG
    assert 0.0 <= sig.strength <= 1.0


def test_overbought_goes_short_from_flat():
    # Monotonic rise -> RSI ~100 (> rsi_sell 70) -> fade short.
    sig = _decide(MeanReversionStrategy(), [100.0 + i for i in range(30)])
    assert sig.side is Side.SHORT
    assert 0.0 <= sig.strength <= 1.0


def test_long_holds_while_still_oversold():
    # Hold an open LONG while RSI is still below the mean (rsi_exit 50).
    long_pos = Position("BTC", Side.LONG, 1.0, 100.0, session_id="S")
    sig = _decide(MeanReversionStrategy(), [100.0 - i for i in range(30)], pos=long_pos)
    assert sig.side is Side.LONG
    assert sig.reason == "hold oversold"


def test_long_exits_when_rsi_reverts_to_mean():
    # An open LONG exits FLAT once RSI reverts up to/above rsi_exit.
    long_pos = Position("BTC", Side.LONG, 1.0, 100.0, session_id="S")
    sig = _decide(MeanReversionStrategy(), [100.0 + i for i in range(30)], pos=long_pos)
    assert sig.side is Side.FLAT
    assert "revert exit" in sig.reason


def test_short_exits_when_rsi_reverts_to_mean():
    short_pos = Position("BTC", Side.SHORT, 1.0, 100.0, session_id="S")
    sig = _decide(MeanReversionStrategy(), [100.0 - i for i in range(30)], pos=short_pos)
    assert sig.side is Side.FLAT
    assert "revert exit" in sig.reason


def test_ctor_rejects_bad_threshold_order():
    with pytest.raises(ValueError):
        MeanReversionStrategy(rsi_buy=70.0, rsi_sell=30.0)   # buy > sell
    with pytest.raises(ValueError):
        MeanReversionStrategy(rsi_buy=30.0, rsi_exit=20.0)   # exit < buy
