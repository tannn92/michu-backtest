"""Tests for the funding-fade strategy (TASK-006, PM/Quant).

Uses a stub FundingProvider so the rolling z-score is deterministic: a single
spike at the last bar drives a large +/- z; flat funding -> std 0 -> FLAT.
"""
from __future__ import annotations

import pytest

from hlbot.core.strategy import Context
from hlbot.core.types import Candle, Position, Side
from hlbot.strategies.funding_fade import FundingFadeStrategy

_STEP = 3_600_000  # hourly bars (funding is hourly)


class _StubFunding:
    """funding_rate(symbol, ts) -> fn(ts); decouples the z-score from real data."""

    def __init__(self, fn):
        self.fn = fn

    def funding_rate(self, symbol, ts):
        return self.fn(int(ts))


def _candles(n, symbol="BTC"):
    return [Candle(symbol, i * _STEP, "1h", 100.0, 100.0, 100.0, 100.0, 1.0) for i in range(n)]


def _decide(strat, n, pos=None):
    candles = _candles(n)
    positions = {"BTC": pos} if pos else None
    ctx = Context.from_candles(candles, positions=positions)
    return strat.on_bar(candles[-1], ctx)


def _spike_at_last(n, value):
    """Funding 0 everywhere except a spike of ``value`` at the last bar's ts."""
    last_ts = (n - 1) * _STEP
    return _StubFunding(lambda ts: value if ts == last_ts else 0.0)


def test_warmup_returns_flat():
    strat = FundingFadeStrategy(funding_provider=_spike_at_last(5, 5.0), lookback=72)
    sig = _decide(strat, 5)
    assert sig.side is Side.FLAT
    assert sig.reason == "warmup"


def test_high_positive_z_goes_short():
    # Spike high funding at last bar -> large +z -> fade SHORT.
    strat = FundingFadeStrategy(funding_provider=_spike_at_last(12, 5.0),
                                lookback=10, z_entry=1.0, z_exit=0.3)
    sig = _decide(strat, 12)
    assert sig.side is Side.SHORT
    assert 0.0 <= sig.strength <= 1.0


def test_large_negative_z_goes_long():
    strat = FundingFadeStrategy(funding_provider=_spike_at_last(12, -5.0),
                                lookback=10, z_entry=1.0, z_exit=0.3)
    sig = _decide(strat, 12)
    assert sig.side is Side.LONG


def test_position_exits_when_funding_normalised():
    # z_entry high, z_exit high, small spike -> |z| below z_exit -> exit FLAT.
    strat = FundingFadeStrategy(funding_provider=_spike_at_last(12, 1.0),
                                lookback=10, z_entry=10.0, z_exit=5.0)
    short_pos = Position("BTC", Side.SHORT, 1.0, 100.0, session_id="S")
    sig = _decide(strat, 12, pos=short_pos)
    assert sig.side is Side.FLAT
    assert "normalised" in sig.reason


def test_flat_funding_is_flat_no_signal():
    # Constant funding -> zero variance -> z undefined -> FLAT (no fabricated edge).
    strat = FundingFadeStrategy(funding_provider=_StubFunding(lambda ts: 0.01),
                                lookback=10, z_entry=1.0, z_exit=0.3)
    sig = _decide(strat, 12)
    assert sig.side is Side.FLAT


def test_ctor_rejects_missing_provider_and_bad_thresholds():
    with pytest.raises(ValueError):
        FundingFadeStrategy(funding_provider=None)
    with pytest.raises(ValueError):
        FundingFadeStrategy(funding_provider=_StubFunding(lambda ts: 0.0),
                            z_entry=1.0, z_exit=1.0)   # z_exit >= z_entry
