"""Tests for the SMA trend-overlay strategy (#014, PM overlay-engine-repr).

The strategy is deliberately minimal: on each *closed* bar, hold 100% long when
``close > SMA(sma_len)`` (the SMA computed over the last ``sma_len`` closes,
*including* the current one, matching pandas ``close.rolling(sma_len).mean()``),
else go flat. The decision is causal — it uses only the current closed bar, and
the engine fills the resulting order at the *next* bar's open, which reproduces
the pandas ``pos = cond.shift(1)`` no-look-ahead convention.
"""
from __future__ import annotations

from hlbot.core.strategy import Context
from hlbot.core.types import Candle, Side
from hlbot.strategies.trend_overlay import TrendOverlayStrategy


def _candles(closes, symbol="BTC"):
    # Wicks tracking close; SMA/decision use close only, so wick shape is irrelevant.
    out = []
    for i, c in enumerate(closes):
        out.append(Candle(symbol, i * 86_400_000, "1d", c, c + 0.1, c - 0.1, c, 1.0))
    return out


def _decide(strat, closes):
    candles = _candles(closes)
    return strat.on_bar(candles[-1], Context.from_candles(candles))


def test_warmup_returns_flat_before_sma_len_bars():
    # Fewer than sma_len closes -> cannot form the SMA -> flat (matches pandas NaN->0).
    strat = TrendOverlayStrategy(sma_len=3)
    sig = _decide(strat, [10.0, 20.0])
    assert sig.side is Side.FLAT
    assert sig.reason == "warmup"


def test_close_above_sma_goes_long():
    # closes=[10,20,30] -> SMA(3)=20, close=30 > 20 -> LONG.
    sig = _decide(TrendOverlayStrategy(sma_len=3), [10.0, 20.0, 30.0])
    assert sig.side is Side.LONG


def test_close_below_or_equal_sma_goes_flat():
    # closes=[30,20,10] -> SMA(3)=20, close=10 <= 20 -> FLAT (not warmup).
    sig = _decide(TrendOverlayStrategy(sma_len=3), [30.0, 20.0, 10.0])
    assert sig.side is Side.FLAT
    assert sig.reason != "warmup"


def test_sma_len_is_configurable():
    # sma_len=2 over [10,20,30] -> SMA=mean(20,30)=25, close=30 > 25 -> LONG,
    # and only 2 bars are needed (no warmup flat at bar 2).
    sig = _decide(TrendOverlayStrategy(sma_len=2), [10.0, 20.0])
    assert sig.side is Side.LONG
